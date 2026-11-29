import {
  BadRequestException,
  ForbiddenException,
  Injectable,
  NotFoundException,
} from '@nestjs/common';
import {
  CategoryStatus,
  EmploymentType,
  JobStatus,
  JobType,
  ModerationTargetType,
  Prisma,
  WorkDayOfWeek,
  WorkScheduleType,
} from '@prisma/client';
import { PaginationQueryDto } from '../common/dto/pagination-query.dto';
import {
  assertCompanyOwnsJob,
  getCompanyProfileForUser,
} from '../common/utils/company-access.util';
import { uniqueJobSlug } from '../common/utils/slug.util';
import { PrismaService } from '../prisma/prisma.service';
import { PaymentRequiredException } from '../common/exceptions/payment-required.exception';
import { MAX_VND_SALARY } from '../common/constants/money.constants';
import { CreateJobDto } from './dto/create-job.dto';
import { PublicJobsQueryDto } from './dto/public-jobs-query.dto';
import { buildPublicJobKeywordWhere } from './job-search.util';
import { UpdateJobDto } from './dto/update-job.dto';

const DEFAULT_POST_DAYS = 30;

@Injectable()
export class JobsService {
  constructor(private readonly prisma: PrismaService) {}

  async createDraft(userId: bigint, dto: CreateJobDto) {
    if (
      dto.schedules?.some(
        (schedule) => schedule.endTime <= schedule.startTime,
      )
    ) {
      throw new BadRequestException(
        'Giờ kết thúc của ca làm phải sau giờ bắt đầu',
      );
    }
    if (dto.salaryMin != null && dto.salaryMin > MAX_VND_SALARY) {
      throw new BadRequestException(
        `Lương tối thiểu vượt giới hạn ${MAX_VND_SALARY.toLocaleString('en-US')} VND`,
      );
    }
    if (dto.salaryMax != null && dto.salaryMax > MAX_VND_SALARY) {
      throw new BadRequestException(
        `Lương tối đa vượt giới hạn ${MAX_VND_SALARY.toLocaleString('en-US')} VND`,
      );
    }
    if (
      dto.salaryMin != null &&
      dto.salaryMax != null &&
      dto.salaryMin > dto.salaryMax
    ) {
      throw new BadRequestException(
        'Lương tối thiểu không được lớn hơn lương tối đa',
      );
    }
    const company = await getCompanyProfileForUser(this.prisma, userId);
    const slug = await uniqueJobSlug(dto.title, async (s) => {
      const found = await this.prisma.job.findUnique({ where: { slug: s } });
      return !!found;
    });
    return this.prisma.job.create({
      data: {
        companyId: company.companyId,
        categoryId: BigInt(dto.categoryId),
        title: dto.title,
        slug,
        description: dto.description,
        requirements: dto.requirements,
        benefits: dto.benefits,
        location: dto.location,
        province: dto.province,
        district: dto.district,
        ward: dto.ward,
        streetAddress: dto.streetAddress,
        detailAddress: dto.detailAddress,
        workScheduleType: dto.workScheduleType,
        schedules: dto.schedules
          ? {
              create: dto.schedules,
            }
          : undefined,
        salaryMin: dto.salaryMin,
        salaryMax: dto.salaryMax,
        salaryCurrency: dto.salaryCurrency ?? 'VND',
        employmentType: dto.employmentType ?? EmploymentType.FULL_TIME,
        experienceLevel: dto.experienceLevel,
        quantity: dto.quantity ?? 1,
        jobType: dto.jobType ?? JobType.NORMAL,
        status: JobStatus.DRAFT,
      },
      include: { category: true },
    });
  }

  async updateJob(userId: bigint, jobId: bigint, dto: UpdateJobDto) {
    if (dto.salaryMin != null && dto.salaryMin > MAX_VND_SALARY) {
      throw new BadRequestException(
        `Lương tối thiểu vượt giới hạn ${MAX_VND_SALARY.toLocaleString('en-US')} VND`,
      );
    }
    if (dto.salaryMax != null && dto.salaryMax > MAX_VND_SALARY) {
      throw new BadRequestException(
        `Lương tối đa vượt giới hạn ${MAX_VND_SALARY.toLocaleString('en-US')} VND`,
      );
    }
    if (
      dto.salaryMin != null &&
      dto.salaryMax != null &&
      dto.salaryMin > dto.salaryMax
    ) {
      throw new BadRequestException(
        'Lương tối thiểu không được lớn hơn lương tối đa',
      );
    }
    const company = await getCompanyProfileForUser(this.prisma, userId);
    const job = await this.getJobOrThrow(jobId);
    assertCompanyOwnsJob(company.companyId, job.companyId);
    if (
      job.status !== JobStatus.DRAFT &&
      job.status !== JobStatus.REJECTED
    ) {
      throw new BadRequestException(
        'Chỉ sửa được tin ở trạng thái nháp hoặc bị từ chối',
      );
    }
    let slug = job.slug;
    if (dto.title && dto.title !== job.title) {
      slug = await uniqueJobSlug(dto.title, async (s) => {
        const found = await this.prisma.job.findFirst({
          where: { slug: s, jobId: { not: jobId } },
        });
        return !!found;
      });
    }
    const { categoryId, schedules, ...rest } = dto;
    if (
      schedules?.some((schedule) => schedule.endTime <= schedule.startTime)
    ) {
      throw new BadRequestException(
        'Giờ kết thúc của ca làm phải sau giờ bắt đầu',
      );
    }
    return this.prisma.$transaction(async (tx) => {
      await tx.job.update({
        where: { jobId },
        data: {
          ...rest,
          categoryId: categoryId ? BigInt(categoryId) : undefined,
          slug,
        },
      });
      if (schedules !== undefined) {
        await tx.jobWorkSchedule.deleteMany({ where: { jobId } });
        if (schedules.length > 0) {
          await tx.jobWorkSchedule.createMany({
            data: schedules.map((schedule) => ({ ...schedule, jobId })),
          });
        }
      }
      return tx.job.findUnique({
        where: { jobId },
        include: { category: true, schedules: true },
      });
    });
  }

  async deleteDraft(userId: bigint, jobId: bigint) {
    const company = await getCompanyProfileForUser(this.prisma, userId);
    const job = await this.getJobOrThrow(jobId);
    assertCompanyOwnsJob(company.companyId, job.companyId);
    if (
      job.status !== JobStatus.DRAFT &&
      job.status !== JobStatus.REJECTED
    ) {
      throw new BadRequestException(
        'Chỉ xóa được tin ở trạng thái nháp hoặc bị từ chối',
      );
    }
    await this.prisma.job.update({
      where: { jobId },
      data: { deletedAt: new Date() },
    });
    return { success: true, jobId: jobId.toString() };
  }

  async submitForModeration(userId: bigint, jobId: bigint) {
    const company = await getCompanyProfileForUser(this.prisma, userId);
    return this.prisma.$transaction(async (tx) => {
      const job = await tx.job.findUnique({ where: { jobId } });
      if (!job || job.deletedAt) {
        throw new NotFoundException('Không tìm thấy tin tuyển dụng');
      }
      assertCompanyOwnsJob(company.companyId, job.companyId);
      if (
        job.status !== JobStatus.DRAFT &&
        job.status !== JobStatus.REJECTED
      ) {
        throw new BadRequestException('Tin không thể gửi duyệt ở trạng thái hiện tại');
      }

      let isPaid = job.isPaid;
      let quotaConsumed = job.quotaConsumed;

      if (!job.quotaConsumed && !job.isPaid) {
        if (job.jobType === JobType.VIP) {
          throw new PaymentRequiredException({
            jobId: jobId.toString(),
            jobType: job.jobType,
            message: 'Tin VIP cần thanh toán trước khi gửi duyệt.',
          });
        }
        const quota = await tx.companyPostingQuota.findUnique({
          where: { companyId: company.companyId },
        });
        if (!quota) {
          throw new BadRequestException('Chưa cấu hình quota đăng tin');
        }
        if (quota.freePostUsed >= quota.freePostLimit) {
          throw new PaymentRequiredException({
            jobId: jobId.toString(),
            jobType: job.jobType,
          });
        }
        await tx.companyPostingQuota.update({
          where: { companyId: company.companyId },
          data: { freePostUsed: { increment: 1 } },
        });
        quotaConsumed = true;
        isPaid = true;
      }

      const updated = await tx.job.update({
        where: { jobId },
        data: {
          status: JobStatus.PENDING,
          isPaid,
          quotaConsumed,
          rejectionReason: null,
        },
      });

      await tx.jobStatusHistory.create({
        data: {
          jobId,
          oldStatus: job.status,
          newStatus: JobStatus.PENDING,
          changedBy: userId,
          reason: 'Gửi kiểm duyệt',
        },
      });

      return updated;
    });
  }

  async listCompanyJobs(userId: bigint, query: PaginationQueryDto) {
    const company = await getCompanyProfileForUser(this.prisma, userId);
    const page = query.page ?? 1;
    const limit = query.limit ?? 20;
    const skip = (page - 1) * limit;
    const [items, total] = await Promise.all([
      this.prisma.job.findMany({
        where: { companyId: company.companyId, deletedAt: null },
        orderBy: { updatedAt: 'desc' },
        skip,
        take: limit,
        include: { category: true },
      }),
      this.prisma.job.count({
        where: { companyId: company.companyId, deletedAt: null },
      }),
    ]);
    return { items, total, page, limit };
  }

  async getCompanyJob(userId: bigint, jobId: bigint) {
    const company = await getCompanyProfileForUser(this.prisma, userId);
    const job = await this.prisma.job.findFirst({
      where: { jobId, companyId: company.companyId, deletedAt: null },
      include: {
        category: true,
        schedules: true,
        statusHistory: { orderBy: { createdAt: 'desc' }, take: 10 },
      },
    });
    if (!job) throw new NotFoundException('Không tìm thấy tin');
    return job;
  }

  private publicJobVisibilityWhere(now = new Date()): Prisma.JobWhereInput {
    return {
      status: JobStatus.APPROVED,
      deletedAt: null,
      OR: [{ expiresAt: null }, { expiresAt: { gt: now } }],
      AND: [
        {
          OR: [
            { jobType: JobType.NORMAL },
            { jobType: JobType.VIP, isPaid: true },
          ],
        },
      ],
    };
  }

  async publicSearchSuggestions(q: string, limit = 8) {
    const keyword = q.trim();
    if (keyword.length < 2) {
      return { titles: [] as string[], categories: [] as { categoryId: string; name: string }[] };
    }
    const now = new Date();
    const keywordWhere = buildPublicJobKeywordWhere(keyword);
    const visibility = this.publicJobVisibilityWhere(now);
    const where: Prisma.JobWhereInput = keywordWhere
      ? {
          ...visibility,
          AND: [
            ...(Array.isArray(visibility.AND)
              ? visibility.AND
              : visibility.AND
                ? [visibility.AND]
                : []),
            keywordWhere,
          ],
        }
      : visibility;

    const [jobs, categories] = await Promise.all([
      this.prisma.job.findMany({
        where,
        select: { title: true },
        distinct: ['title'],
        take: Math.min(limit, 12),
        orderBy: { publishedAt: 'desc' },
      }),
      this.prisma.category.findMany({
        where: {
          categoryName: { contains: keyword },
          status: CategoryStatus.ACTIVE,
        },
        select: { categoryId: true, categoryName: true },
        take: 6,
        orderBy: { categoryName: 'asc' },
      }),
    ]);

    return {
      titles: jobs.map((j) => j.title),
      categories: categories.map((c) => ({
        categoryId: c.categoryId.toString(),
        name: c.categoryName,
      })),
    };
  }

  async listPublic(query: PublicJobsQueryDto) {
    const page = query.page ?? 1;
    const limit = query.limit ?? 20;
    const skip = (page - 1) * limit;
    const now = new Date();

    const where: Prisma.JobWhereInput = {
      ...this.publicJobVisibilityWhere(now),
    };

    const keyword = (query.keyword ?? query.q)?.trim();
    const keywordWhere = buildPublicJobKeywordWhere(keyword);
    if (keywordWhere) {
      where.AND = [
        ...(Array.isArray(where.AND) ? where.AND : []),
        keywordWhere,
      ];
    }
    if (query.categoryId) {
      where.categoryId = BigInt(query.categoryId);
    }
    if (query.city) {
      where.location = { contains: query.city };
    }
    if (query.province) {
      where.province = query.province;
    }
    if (query.ward) {
      where.ward = query.ward;
    }
    if (query.jobType) {
      where.workScheduleType = query.jobType as WorkScheduleType;
    }
    const scheduleWhere: Prisma.JobWorkScheduleWhereInput = {};
    if (query.dayOfWeek) {
      scheduleWhere.dayOfWeek = query.dayOfWeek as WorkDayOfWeek;
    }
    if (query.startTime) {
      scheduleWhere.startTime = { gte: query.startTime };
    }
    if (query.endTime) {
      scheduleWhere.endTime = { lte: query.endTime };
    }
    if (Object.keys(scheduleWhere).length > 0) {
      where.schedules = { some: scheduleWhere };
    }
    if (query.salaryMin != null) {
      where.salaryMax = { gte: query.salaryMin };
    }

    const [items, total] = await Promise.all([
      this.prisma.job.findMany({
        where,
        skip,
        take: limit,
        orderBy: [
          { promotionTopUntil: 'desc' },
          { featuredUntil: 'desc' },
          { jobType: 'desc' },
          { publishedAt: 'desc' },
        ],
        include: {
          category: true,
          schedules: true,
          company: {
            select: {
              companyId: true,
              companyName: true,
              city: true,
              logoAssetId: true,
              verificationStatus: true,
            },
          },
        },
      }),
      this.prisma.job.count({ where }),
    ]);

    return { items, total, page, limit };
  }

  async getPublicBySlug(slug: string) {
    const now = new Date();
    const job = await this.prisma.job.findFirst({
      where: {
        slug,
        status: JobStatus.APPROVED,
        deletedAt: null,
        OR: [{ expiresAt: null }, { expiresAt: { gt: now } }],
      },
      include: {
        category: true,
        company: {
          select: {
            companyId: true,
            companyName: true,
            description: true,
            website: true,
            city: true,
            logoAssetId: true,
            verificationStatus: true,
          },
        },
      },
    });
    if (!job) throw new NotFoundException('Tin tuyển dụng không tồn tại hoặc đã hết hạn');
    return job;
  }

  async pauseJob(userId: bigint, jobId: bigint) {
    const company = await getCompanyProfileForUser(this.prisma, userId);
    const job = await this.getJobOrThrow(jobId);
    assertCompanyOwnsJob(company.companyId, job.companyId);
    if (job.status !== JobStatus.APPROVED) {
      throw new BadRequestException(
        'Chỉ tạm dừng được tin đang hiển thị (Đang tuyển)',
      );
    }
    return this.transitionJobStatus(
      userId,
      jobId,
      job.status,
      JobStatus.PAUSED,
      'Tạm dừng tin',
    );
  }

  async resumeJob(userId: bigint, jobId: bigint) {
    const company = await getCompanyProfileForUser(this.prisma, userId);
    const job = await this.getJobOrThrow(jobId);
    assertCompanyOwnsJob(company.companyId, job.companyId);
    if (job.status !== JobStatus.PAUSED) {
      throw new BadRequestException(
        'Chỉ tiếp tục được tin đang tạm dừng. Tin đã đóng không thể mở lại.',
      );
    }
    const now = new Date();
    if (job.expiresAt && job.expiresAt <= now) {
      throw new BadRequestException(
        'Tin đã hết hạn. Không thể tiếp tục hiển thị.',
      );
    }
    return this.transitionJobStatus(
      userId,
      jobId,
      job.status,
      JobStatus.APPROVED,
      'Tiếp tục hiển thị tin',
    );
  }

  async closeJob(userId: bigint, jobId: bigint) {
    const company = await getCompanyProfileForUser(this.prisma, userId);
    const job = await this.getJobOrThrow(jobId);
    assertCompanyOwnsJob(company.companyId, job.companyId);
    if (
      job.status !== JobStatus.APPROVED &&
      job.status !== JobStatus.PAUSED
    ) {
      throw new BadRequestException(
        'Chỉ đóng được tin đang tuyển hoặc đang tạm dừng',
      );
    }
    return this.transitionJobStatus(
      userId,
      jobId,
      job.status,
      JobStatus.CLOSED,
      'Đóng tin — kết thúc tuyển dụng',
    );
  }

  private async transitionJobStatus(
    userId: bigint,
    jobId: bigint,
    oldStatus: JobStatus,
    newStatus: JobStatus,
    reason: string,
  ) {
    return this.prisma.$transaction(async (tx) => {
      const updated = await tx.job.update({
        where: { jobId },
        data: { status: newStatus },
      });
      await tx.jobStatusHistory.create({
        data: {
          jobId,
          oldStatus,
          newStatus,
          changedBy: userId,
          reason,
        },
      });
      return updated;
    });
  }

  async listPending(query: PaginationQueryDto) {
    const page = query.page ?? 1;
    const limit = query.limit ?? 20;
    const skip = (page - 1) * limit;
    const where = { status: JobStatus.PENDING, deletedAt: null };
    const [items, total] = await Promise.all([
      this.prisma.job.findMany({
        where,
        skip,
        take: limit,
        orderBy: { updatedAt: 'asc' },
        include: {
          category: true,
          company: { select: { companyId: true, companyName: true, city: true } },
        },
      }),
      this.prisma.job.count({ where }),
    ]);
    return { items, total, page, limit };
  }

  async getPendingJobDetails(jobId: bigint) {
    const job = await this.prisma.job.findFirst({
      where: { jobId, status: JobStatus.PENDING, deletedAt: null },
      include: {
        category: { select: { categoryName: true } },
        company: {
          select: {
            companyName: true,
            description: true,
            website: true,
            city: true,
            verificationStatus: true,
          },
        },
        schedules: { orderBy: { dayOfWeek: 'asc' } },
        promotions: { orderBy: { createdAt: 'asc' } },
      },
    });
    if (!job) throw new NotFoundException('Không tìm thấy tin đang chờ duyệt');
    return job;
  }

  async approveJob(staffUserId: bigint, jobId: bigint) {
    return this.moderateJob(staffUserId, jobId, JobStatus.APPROVED);
  }

  async rejectJob(staffUserId: bigint, jobId: bigint, reason: string) {
    if (!reason?.trim()) {
      throw new BadRequestException('Cần lý do từ chối');
    }
    return this.moderateJob(staffUserId, jobId, JobStatus.REJECTED, reason);
  }

  private async moderateJob(
    staffUserId: bigint,
    jobId: bigint,
    newStatus: typeof JobStatus.APPROVED | typeof JobStatus.REJECTED,
    rejectionReason?: string,
  ) {
    return this.prisma.$transaction(async (tx) => {
      const job = await tx.job.findUnique({
        where: { jobId },
        include: { company: { select: { userId: true } } },
      });
      if (!job || job.deletedAt) {
        throw new NotFoundException('Không tìm thấy tin');
      }
      if (job.status !== JobStatus.PENDING) {
        throw new BadRequestException('Tin không ở trạng thái chờ duyệt');
      }

      const now = new Date();
      const expiresAt =
        newStatus === JobStatus.APPROVED
          ? new Date(now.getTime() + DEFAULT_POST_DAYS * 86400000)
          : job.expiresAt;

      const updated = await tx.job.update({
        where: { jobId },
        data: {
          status: newStatus,
          moderatedBy: staffUserId,
          moderatedAt: now,
          rejectionReason:
            newStatus === JobStatus.REJECTED ? rejectionReason : null,
          publishedAt: newStatus === JobStatus.APPROVED ? now : null,
          expiresAt: newStatus === JobStatus.APPROVED ? expiresAt : job.expiresAt,
        },
      });

      await tx.jobStatusHistory.create({
        data: {
          jobId,
          oldStatus: job.status,
          newStatus,
          changedBy: staffUserId,
          reason: rejectionReason ?? 'Duyệt tin',
        },
      });

      await tx.moderationLog.create({
        data: {
          actorId: staffUserId,
          targetType: ModerationTargetType.JOB,
          targetId: jobId,
          action: newStatus === JobStatus.APPROVED ? 'JOB_APPROVE' : 'JOB_REJECT',
          reason: rejectionReason,
          beforeData: { status: job.status },
          afterData: { status: newStatus },
        },
      });

      await tx.notification.create({
        data: {
          userId: job.company.userId,
          notificationType: 'JOB_MODERATION',
          title:
            newStatus === JobStatus.APPROVED
              ? 'Tin tuyển dụng đã được duyệt'
              : 'Tin tuyển dụng bị từ chối',
          content:
            newStatus === JobStatus.APPROVED
              ? `Tin "${job.title}" đã được duyệt và đang hiển thị.`
              : `Tin "${job.title}" bị từ chối.${rejectionReason ? ` Lý do: ${rejectionReason}` : ''}`,
          referenceType: 'JOB',
          referenceId: jobId,
        },
      });

      return updated;
    });
  }

  private async getJobOrThrow(jobId: bigint) {
    const job = await this.prisma.job.findFirst({
      where: { jobId, deletedAt: null },
    });
    if (!job) throw new NotFoundException('Không tìm thấy tin tuyển dụng');
    return job;
  }
}
