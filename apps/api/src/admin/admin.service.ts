import {
  BadRequestException,
  ConflictException,
  Injectable,
  NotFoundException,
} from '@nestjs/common';
import {
  JobStatus,
  ModerationTargetType,
  OrderItemType,
  OrderStatus,
  PaymentStatus,
  PromotionFeatureCode,
  ReportStatus,
  UserRole,
  UserStatus,
  VerificationStatus,
  WalletTransactionStatus,
  WalletTransactionType,
} from '@prisma/client';
import {
  assertStaffOrAdmin,
  assertSuperAdmin,
} from '../common/utils/staff-access.util';
import { NotificationsService } from '../notifications/notifications.service';
import { PrismaService } from '../prisma/prisma.service';
import * as argon2 from 'argon2';
import { AdminResetPasswordDto } from './dto/admin-reset-password.dto';
import { AdminUpdateUserStatusDto } from './dto/admin-update-user-status.dto';
import { CreateStaffDto } from './dto/create-staff.dto';
import { VerifyCompanyDto } from './dto/verify-company.dto';

@Injectable()
export class AdminService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly notifications: NotificationsService,
  ) {}

  async staffOverview(role: UserRole) {
    assertStaffOrAdmin(role);
    const [
      pendingJobs,
      pendingReports,
      inReviewReports,
      pendingCompanies,
      totalUsers,
      totalApplications,
    ] = await Promise.all([
      this.prisma.job.count({
        where: { status: JobStatus.PENDING, deletedAt: null },
      }),
      this.prisma.userReport.count({ where: { status: ReportStatus.PENDING } }),
      this.prisma.userReport.count({
        where: { status: ReportStatus.IN_REVIEW },
      }),
      this.prisma.companyProfile.count({
        where: { verificationStatus: VerificationStatus.PENDING },
      }),
      this.prisma.user.count({ where: { deletedAt: null } }),
      this.prisma.application.count(),
    ]);
    return {
      pendingJobs,
      pendingReports,
      inReviewReports,
      pendingCompanies,
      totalUsers,
      totalApplications,
    };
  }

  async superOverview(role: UserRole) {
    assertSuperAdmin(role);
    const staff = await this.staffOverview(role);
    const paidOrders = await this.prisma.order.count({
      where: { status: OrderStatus.PAID },
    });
    return {
      ...staff,
      paidOrders,
    };
  }

  async financeOverview(role: UserRole, query: { from?: string; to?: string }) {
    assertSuperAdmin(role);

    const today = new Date();
    const toDate = query.to
      ? new Date(`${query.to}T00:00:00.000Z`)
      : new Date(
          Date.UTC(
            today.getUTCFullYear(),
            today.getUTCMonth(),
            today.getUTCDate(),
          ),
        );
    const fromDate = query.from
      ? new Date(`${query.from}T00:00:00.000Z`)
      : new Date(Date.UTC(toDate.getUTCFullYear(), toDate.getUTCMonth() - 11, 1));

    if (
      Number.isNaN(fromDate.getTime()) ||
      Number.isNaN(toDate.getTime()) ||
      fromDate > toDate
    ) {
      throw new BadRequestException('Khoảng thời gian không hợp lệ');
    }

    const toExclusive = new Date(toDate.getTime() + 24 * 60 * 60 * 1000);
    const inRange = { gte: fromDate, lt: toExclusive };
    const [wallets, walletTransactions, successfulPayments] = await Promise.all([
      this.prisma.companyWallet.aggregate({ _sum: { balanceVnd: true } }),
      this.prisma.walletTransaction.findMany({
        where: {
          status: WalletTransactionStatus.COMPLETED,
          type: WalletTransactionType.JOB_PUBLISH,
          OR: [
            { completedAt: inRange },
            { completedAt: null, createdAt: inRange },
          ],
        },
        select: {
          type: true,
          amountVnd: true,
          createdAt: true,
          completedAt: true,
          lines: { select: { amountVnd: true, featureCode: true } },
        },
      }),
      this.prisma.paymentTransaction.findMany({
        where: {
          status: PaymentStatus.SUCCESS,
          paidAt: inRange,
          order: {
            status: OrderStatus.PAID,
            items: {
              some: {
                itemType: {
                  in: [
                    OrderItemType.WALLET_TOPUP,
                    OrderItemType.NORMAL_POST,
                    OrderItemType.VIP_UPGRADE,
                  ],
                },
              },
            },
            payments: { none: { status: PaymentStatus.REFUNDED } },
          },
        },
        select: {
          amount: true,
          paidAt: true,
          order: {
            select: {
              paidAt: true,
              items: { select: { itemType: true } },
            },
          },
        },
      }),
    ]);

    const revenueByCode: Record<string, bigint> = {
      JOB_POST: 0n,
      TOP_LISTING: 0n,
      HIGHLIGHT: 0n,
      FEATURED: 0n,
    };
    const monthly = new Map<
      string,
      { deposited: bigint; revenue: bigint }
    >();
    for (
      let cursor = new Date(
        Date.UTC(fromDate.getUTCFullYear(), fromDate.getUTCMonth(), 1),
      );
      cursor < toExclusive;
      cursor = new Date(Date.UTC(cursor.getUTCFullYear(), cursor.getUTCMonth() + 1, 1))
    ) {
      const month = cursor.toISOString().slice(0, 7);
      monthly.set(month, { deposited: 0n, revenue: 0n });
    }

    let topUpTotal = 0n;
    const addMonthly = (date: Date, field: 'deposited' | 'revenue', value: bigint) => {
      const bucket = monthly.get(date.toISOString().slice(0, 7));
      if (bucket) bucket[field] += value;
    };

    for (const transaction of walletTransactions) {
      const transactionDate = transaction.completedAt ?? transaction.createdAt;
      const spent = transaction.amountVnd < 0n ? -transaction.amountVnd : 0n;
      if (spent === 0n) continue;
      if (transaction.lines.length === 0) {
        revenueByCode.JOB_POST += spent;
      } else {
        let classified = 0n;
        const lineTotals: Record<string, bigint> = {};
        for (const line of transaction.lines) {
          const amount = BigInt(line.amountVnd);
          const code = line.featureCode ?? 'JOB_POST';
          if (code in revenueByCode) {
            lineTotals[code] = (lineTotals[code] ?? 0n) + amount;
            classified += amount;
          }
        }
        if (classified > spent) {
          // Keep the revenue total tied to the actual wallet debit if old line data is inconsistent.
          revenueByCode.JOB_POST += spent;
        } else {
          for (const [code, amount] of Object.entries(lineTotals)) {
            revenueByCode[code] += amount;
          }
          revenueByCode.JOB_POST += spent - classified;
        }
      }
      addMonthly(transactionDate, 'revenue', spent);
    }

    for (const payment of successfulPayments) {
      const amount = BigInt(payment.amount.toFixed(0));
      if (amount <= 0n) continue;
      const paidDate = payment.paidAt ?? payment.order.paidAt;
      const isWalletTopUp = payment.order.items.some(
        (item) => item.itemType === OrderItemType.WALLET_TOPUP,
      );
      if (isWalletTopUp) {
        topUpTotal += amount;
        if (paidDate) addMonthly(paidDate, 'deposited', amount);
      } else {
        revenueByCode.JOB_POST += amount;
        if (paidDate) addMonthly(paidDate, 'revenue', amount);
      }
    }

    const labels: Record<string, string> = {
      JOB_POST: 'Đăng tin tuyển dụng',
      TOP_LISTING: 'Đẩy tin lên đầu',
      HIGHLIGHT: 'Làm nổi bật tin',
      FEATURED: 'Tin nổi bật trang chủ',
    };
    const totalRevenue = Object.values(revenueByCode).reduce(
      (total, amount) => total + amount,
      0n,
    );

    return {
      range: {
        from: fromDate.toISOString().slice(0, 10),
        to: toDate.toISOString().slice(0, 10),
      },
      totals: {
        depositedVnd: topUpTotal.toString(),
        serviceRevenueVnd: totalRevenue.toString(),
        walletBalancesVnd: (wallets._sum.balanceVnd ?? 0n).toString(),
      },
      revenueBreakdown: Object.entries(revenueByCode).map(([code, amount]) => ({
        code,
        label: labels[code],
        amountVnd: amount.toString(),
        percent:
          totalRevenue > 0n
            ? Number((amount * 10_000n) / totalRevenue) / 100
            : 0,
      })),
      monthly: Array.from(monthly, ([month, amounts]) => ({
        month,
        depositedVnd: amounts.deposited.toString(),
        serviceRevenueVnd: amounts.revenue.toString(),
      })),
    };
  }

  listCompaniesPendingVerification(role: UserRole) {
    assertStaffOrAdmin(role);
    return this.prisma.companyProfile.findMany({
      where: { verificationStatus: VerificationStatus.PENDING },
      orderBy: { createdAt: 'asc' },
      take: 50,
      include: {
        user: { select: { email: true, fullName: true, phone: true } },
      },
    });
  }

  async getPendingCompanyVerification(role: UserRole, companyId: bigint) {
    assertStaffOrAdmin(role);
    const company = await this.prisma.companyProfile.findFirst({
      where: {
        companyId,
        verificationStatus: VerificationStatus.PENDING,
      },
      include: {
        user: { select: { email: true, fullName: true, phone: true } },
        logoAsset: { select: { secureUrl: true } },
      },
    });
    if (!company) {
      throw new NotFoundException('Không tìm thấy hồ sơ công ty chờ xác minh');
    }
    return company;
  }

  async verifyCompany(
    actorId: bigint,
    role: UserRole,
    companyId: bigint,
    dto: VerifyCompanyDto,
  ) {
    assertStaffOrAdmin(role);
    const company = await this.prisma.companyProfile.findUnique({
      where: { companyId },
    });
    if (!company) throw new NotFoundException('Không tìm thấy công ty');

    return this.prisma.$transaction(async (tx) => {
      const updated = await tx.companyProfile.update({
        where: { companyId },
        data: {
          verificationStatus: dto.status,
          verifiedBy: actorId,
          verifiedAt: new Date(),
        },
      });
      await tx.moderationLog.create({
        data: {
          actorId,
          targetType: ModerationTargetType.COMPANY,
          targetId: companyId,
          action:
            dto.status === VerificationStatus.VERIFIED
              ? 'COMPANY_VERIFY'
              : 'COMPANY_VERIFY_REJECT',
          reason: dto.note,
          beforeData: {
            verificationStatus: company.verificationStatus,
          },
          afterData: { verificationStatus: dto.status },
        },
      });
      await tx.auditLog.create({
        data: {
          actorId,
          action: 'COMPANY_VERIFICATION',
          entityType: 'COMPANY',
          entityId: companyId,
          afterData: { status: dto.status, note: dto.note },
        },
      });
      return { updated, companyUserId: company.userId };
    }).then(async ({ updated, companyUserId }) => {
      await this.notifications.create({
        userId: companyUserId,
        notificationType: 'COMPANY_VERIFICATION',
        title: 'Xác minh công ty',
        content:
          dto.status === VerificationStatus.VERIFIED
            ? 'Hồ sơ công ty đã được xác minh.'
            : `Xác minh bị từ chối.${dto.note ? ` ${dto.note}` : ''}`,
        referenceType: 'COMPANY',
        referenceId: companyId,
      });
      return updated;
    });
  }

  listStaff(role: UserRole) {
    assertSuperAdmin(role);
    return this.prisma.user.findMany({
      where: { role: UserRole.STAFF, deletedAt: null },
      orderBy: { createdAt: 'desc' },
      include: { staffProfile: true },
    });
  }

  async createStaff(actorId: bigint, role: UserRole, dto: CreateStaffDto) {
    assertSuperAdmin(role);
    const exists = await this.prisma.user.findUnique({
      where: { email: dto.email.toLowerCase() },
    });
    if (exists) throw new ConflictException('Email đã tồn tại');
    const codeUsed = await this.prisma.staffProfile.findUnique({
      where: { employeeCode: dto.employeeCode },
    });
    if (codeUsed) throw new ConflictException('Mã nhân viên đã tồn tại');

    const passwordHash = await argon2.hash(dto.password);
    return this.prisma.$transaction(async (tx) => {
      const user = await tx.user.create({
        data: {
          email: dto.email.toLowerCase(),
          passwordHash,
          fullName: dto.fullName,
          role: UserRole.STAFF,
          status: UserStatus.ACTIVE,
          emailVerifiedAt: new Date(),
        },
      });
      await tx.staffProfile.create({
        data: {
          userId: user.userId,
          employeeCode: dto.employeeCode,
          department: dto.department,
          position: dto.position,
          hiredAt: new Date(),
        },
      });
      await tx.auditLog.create({
        data: {
          actorId,
          action: 'STAFF_CREATE',
          entityType: 'USER',
          entityId: user.userId,
          afterData: { email: user.email, employeeCode: dto.employeeCode },
        },
      });
      return user;
    });
  }

  async setStaffActive(
    actorId: bigint,
    role: UserRole,
    userId: bigint,
    active: boolean,
  ) {
    assertSuperAdmin(role);
    const user = await this.prisma.user.findFirst({
      where: { userId, role: UserRole.STAFF },
    });
    if (!user) throw new NotFoundException('Không tìm thấy staff');
    return this.prisma.user.update({
      where: { userId },
      data: {
        status: active ? UserStatus.ACTIVE : UserStatus.SUSPENDED,
      },
    });
  }

  listPlatformUsers(
    role: UserRole,
    filters: {
      role?: UserRole;
      status?: UserStatus;
      search?: string;
      limit?: number;
    },
  ) {
    assertStaffOrAdmin(role);
    const take = Math.min(Math.max(filters.limit ?? 100, 1), 200);
    const platformRole =
      filters.role === UserRole.STUDENT || filters.role === UserRole.COMPANY
        ? filters.role
        : { in: [UserRole.STUDENT, UserRole.COMPANY] };

    const q = filters.search?.trim();
    return this.prisma.user.findMany({
      where: {
        deletedAt: null,
        role: platformRole,
        ...(filters.status ? { status: filters.status } : {}),
        ...(q
          ? {
              OR: [
                { email: { contains: q } },
                { fullName: { contains: q } },
                { phone: { contains: q } },
              ],
            }
          : {}),
      },
      orderBy: [{ status: 'asc' }, { lastLoginAt: 'desc' }, { createdAt: 'desc' }],
      take,
      select: {
        userId: true,
        email: true,
        fullName: true,
        phone: true,
        role: true,
        status: true,
        emailVerifiedAt: true,
        lastLoginAt: true,
        createdAt: true,
        studentProfile: {
          select: { schoolName: true, major: true, city: true },
        },
        companyProfile: {
          select: {
            companyName: true,
            city: true,
            verificationStatus: true,
          },
        },
      },
    });
  }

  async resetPlatformUserPassword(
    actorId: bigint,
    role: UserRole,
    userId: bigint,
    dto: AdminResetPasswordDto,
  ) {
    assertSuperAdmin(role);
    const user = await this.prisma.user.findFirst({
      where: {
        userId,
        deletedAt: null,
        role: { in: [UserRole.STUDENT, UserRole.COMPANY] },
      },
    });
    if (!user) {
      throw new NotFoundException('Không tìm thấy tài khoản sinh viên / công ty');
    }
    const passwordHash = await argon2.hash(dto.newPassword);
    await this.prisma.$transaction(async (tx) => {
      await tx.user.update({
        where: { userId },
        data: { passwordHash },
      });
      await tx.refreshToken.deleteMany({ where: { userId } });
      await tx.auditLog.create({
        data: {
          actorId,
          action: 'ADMIN_RESET_PASSWORD',
          entityType: 'USER',
          entityId: userId,
          afterData: { email: user.email, role: user.role },
        },
      });
    });
    return { success: true, userId: userId.toString() };
  }

  async setPlatformUserStatus(
    actorId: bigint,
    role: UserRole,
    userId: bigint,
    dto: AdminUpdateUserStatusDto,
  ) {
    assertSuperAdmin(role);
    const user = await this.prisma.user.findFirst({
      where: {
        userId,
        deletedAt: null,
        role: { in: [UserRole.STUDENT, UserRole.COMPANY] },
      },
    });
    if (!user) {
      throw new NotFoundException('Không tìm thấy tài khoản sinh viên / công ty');
    }
    const updated = await this.prisma.$transaction(async (tx) => {
      const u = await tx.user.update({
        where: { userId },
        data: { status: dto.status },
      });
      if (
        dto.status === UserStatus.SUSPENDED ||
        dto.status === UserStatus.BANNED
      ) {
        await tx.refreshToken.deleteMany({ where: { userId } });
      }
      await tx.auditLog.create({
        data: {
          actorId,
          action: 'ADMIN_USER_STATUS',
          entityType: 'USER',
          entityId: userId,
          beforeData: { status: user.status },
          afterData: { status: dto.status },
        },
      });
      return u;
    });
    return updated;
  }

  listAuditLogs(role: UserRole, limit = 50) {
    assertSuperAdmin(role);
    return this.prisma.auditLog.findMany({
      orderBy: { createdAt: 'desc' },
      take: Math.min(limit, 100),
      include: {
        actor: { select: { fullName: true, email: true, role: true } },
      },
    });
  }
}
