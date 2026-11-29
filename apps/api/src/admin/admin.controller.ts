import {
  Body,
  Controller,
  Get,
  Param,
  Patch,
  Post,
  Query,
  UseGuards,
} from '@nestjs/common';
import { ApiBearerAuth, ApiOperation, ApiTags } from '@nestjs/swagger';
import { UserRole, UserStatus } from '@prisma/client';
import { CurrentUser } from '../common/decorators/current-user.decorator';
import { Roles } from '../common/decorators/roles.decorator';
import { JwtAuthGuard } from '../common/guards/jwt-auth.guard';
import { RolesGuard } from '../common/guards/roles.guard';
import { PromotionFeatureCode } from '@prisma/client';
import { PostingFeeService } from '../posting/posting-fee.service';
import { AdminService } from './admin.service';
import { AdminResetPasswordDto } from './dto/admin-reset-password.dto';
import { AdminUpdateUserStatusDto } from './dto/admin-update-user-status.dto';
import { CreateStaffDto } from './dto/create-staff.dto';
import { FinanceDashboardQueryDto } from './dto/finance-dashboard-query.dto';
import { VerifyCompanyDto } from './dto/verify-company.dto';

@ApiTags('admin')
@ApiBearerAuth()
@UseGuards(JwtAuthGuard, RolesGuard)
@Controller('admin')
export class AdminController {
  constructor(
    private readonly adminService: AdminService,
    private readonly postingFee: PostingFeeService,
  ) {}

  @Get('dashboard/staff')
  @Roles(UserRole.STAFF, UserRole.SUPER_ADMIN)
  @ApiOperation({ summary: 'Tổng quan Staff' })
  staffDashboard(@CurrentUser() user: { role: UserRole }) {
    return this.adminService.staffOverview(user.role);
  }

  @Get('dashboard/super')
  @Roles(UserRole.SUPER_ADMIN)
  @ApiOperation({ summary: 'Tổng quan Super Admin (doanh thu)' })
  superDashboard(@CurrentUser() user: { role: UserRole }) {
    return this.adminService.superOverview(user.role);
  }

  @Get('dashboard/finance')
  @Roles(UserRole.SUPER_ADMIN)
  @ApiOperation({ summary: 'Phân tích nạp ví và doanh thu dịch vụ' })
  financeDashboard(
    @CurrentUser() user: { role: UserRole },
    @Query() query: FinanceDashboardQueryDto,
  ) {
    return this.adminService.financeOverview(user.role, query);
  }

  @Get('companies/pending-verification')
  @Roles(UserRole.STAFF, UserRole.SUPER_ADMIN)
  @ApiOperation({ summary: 'Công ty chờ xác minh' })
  pendingCompanies(@CurrentUser() user: { role: UserRole }) {
    return this.adminService.listCompaniesPendingVerification(user.role);
  }

  @Get('companies/:companyId/pending-verification')
  @Roles(UserRole.STAFF, UserRole.SUPER_ADMIN)
  @ApiOperation({ summary: 'Xem chi tiết hồ sơ công ty chờ xác minh' })
  pendingCompanyDetails(
    @CurrentUser() user: { role: UserRole },
    @Param('companyId') companyId: string,
  ) {
    return this.adminService.getPendingCompanyVerification(
      user.role,
      BigInt(companyId),
    );
  }

  @Post('companies/:companyId/verify')
  @Roles(UserRole.STAFF, UserRole.SUPER_ADMIN)
  @ApiOperation({ summary: 'Xác minh / từ chối hồ sơ công ty' })
  verifyCompany(
    @CurrentUser() user: { userId: string; role: UserRole },
    @Param('companyId') companyId: string,
    @Body() dto: VerifyCompanyDto,
  ) {
    return this.adminService.verifyCompany(
      BigInt(user.userId),
      user.role,
      BigInt(companyId),
      dto,
    );
  }

  @Get('staff')
  @Roles(UserRole.SUPER_ADMIN)
  @ApiOperation({ summary: 'Danh sách nhân viên Staff' })
  listStaff(@CurrentUser() user: { role: UserRole }) {
    return this.adminService.listStaff(user.role);
  }

  @Post('staff')
  @Roles(UserRole.SUPER_ADMIN)
  @ApiOperation({ summary: 'Tạo tài khoản Staff' })
  createStaff(
    @CurrentUser() user: { userId: string; role: UserRole },
    @Body() dto: CreateStaffDto,
  ) {
    return this.adminService.createStaff(
      BigInt(user.userId),
      user.role,
      dto,
    );
  }

  @Post('staff/:userId/suspend')
  @Roles(UserRole.SUPER_ADMIN)
  suspendStaff(
    @CurrentUser() user: { userId: string; role: UserRole },
    @Param('userId') userId: string,
  ) {
    return this.adminService.setStaffActive(
      BigInt(user.userId),
      user.role,
      BigInt(userId),
      false,
    );
  }

  @Post('staff/:userId/activate')
  @Roles(UserRole.SUPER_ADMIN)
  activateStaff(
    @CurrentUser() user: { userId: string; role: UserRole },
    @Param('userId') userId: string,
  ) {
    return this.adminService.setStaffActive(
      BigInt(user.userId),
      user.role,
      BigInt(userId),
      true,
    );
  }

  @Get('users')
  @Roles(UserRole.STAFF, UserRole.SUPER_ADMIN)
  @ApiOperation({ summary: 'Danh sách tài khoản SV / NTD' })
  platformUsers(
    @CurrentUser() user: { role: UserRole },
    @Query('role') role?: UserRole,
    @Query('status') status?: UserStatus,
    @Query('search') search?: string,
    @Query('limit') limit?: number,
  ) {
    return this.adminService.listPlatformUsers(user.role, {
      role,
      status,
      search,
      limit: limit ? Number(limit) : undefined,
    });
  }

  @Patch('users/:userId/password')
  @Roles(UserRole.SUPER_ADMIN)
  @ApiOperation({ summary: 'Đặt lại mật khẩu SV / NTD (Super Admin)' })
  resetUserPassword(
    @CurrentUser() user: { userId: string; role: UserRole },
    @Param('userId') userId: string,
    @Body() dto: AdminResetPasswordDto,
  ) {
    return this.adminService.resetPlatformUserPassword(
      BigInt(user.userId),
      user.role,
      BigInt(userId),
      dto,
    );
  }

  @Patch('users/:userId/status')
  @Roles(UserRole.SUPER_ADMIN)
  @ApiOperation({ summary: 'Cập nhật trạng thái SV / NTD' })
  updateUserStatus(
    @CurrentUser() user: { userId: string; role: UserRole },
    @Param('userId') userId: string,
    @Body() dto: AdminUpdateUserStatusDto,
  ) {
    return this.adminService.setPlatformUserStatus(
      BigInt(user.userId),
      user.role,
      BigInt(userId),
      dto,
    );
  }

  @Get('posting-config')
  @Roles(UserRole.SUPER_ADMIN)
  @ApiOperation({ summary: 'Cấu hình phí đăng tin & gói quảng bá' })
  getPostingConfig() {
    return Promise.all([
      this.postingFee.getConfig(),
      this.postingFee.listAllPromotions(),
    ]).then(([config, promotions]) => ({ config, promotions }));
  }

  @Patch('posting-config')
  @Roles(UserRole.SUPER_ADMIN)
  @ApiOperation({ summary: 'Cập nhật phí cơ bản / lượt miễn phí' })
  patchPostingConfig(
    @Body() body: { basePostFeeVnd?: number; freePostAllowance?: number },
  ) {
    return this.postingFee.updateConfig(body);
  }

  @Patch('posting-promotions/:code')
  @Roles(UserRole.SUPER_ADMIN)
  @ApiOperation({ summary: 'Cập nhật gói quảng bá' })
  patchPromotion(
    @Param('code') code: PromotionFeatureCode,
    @Body()
    body: {
      displayName?: string;
      description?: string;
      priceVnd?: number;
      durationDays?: number;
      isActive?: boolean;
      sortOrder?: number;
    },
  ) {
    return this.postingFee.patchPromotion(code, body);
  }

  @Get('audit-logs')
  @Roles(UserRole.SUPER_ADMIN)
  @ApiOperation({ summary: 'Nhật ký quản trị' })
  auditLogs(
    @CurrentUser() user: { role: UserRole },
    @Query('limit') limit?: number,
  ) {
    return this.adminService.listAuditLogs(user.role, limit);
  }
}
