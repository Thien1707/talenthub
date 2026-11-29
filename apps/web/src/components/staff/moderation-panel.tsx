"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Eye, Loader2, X } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { api } from "@/lib/api/client";
import { formatVND } from "@/lib/format-money";

type PendingJob = {
  jobId: string;
  title: string;
  location: string;
  jobType: string;
  company?: { companyName: string };
};

type PendingJobDetails = {
  jobId: string;
  title: string;
  description: string;
  requirements: string;
  benefits: string | null;
  location: string;
  province: string | null;
  district: string | null;
  ward: string | null;
  streetAddress: string | null;
  detailAddress: string | null;
  workScheduleType: string | null;
  salaryMin: string | number | null;
  salaryMax: string | number | null;
  salaryCurrency: string;
  employmentType: string;
  experienceLevel: string | null;
  quantity: number;
  jobType: string;
  isPaid: boolean;
  quotaConsumed: boolean;
  createdAt: string;
  updatedAt: string;
  category: { categoryName: string };
  company: {
    companyName: string;
    description: string | null;
    website: string | null;
    city: string | null;
    verificationStatus: string;
  };
  schedules: {
    dayOfWeek: string;
    startTime: string;
    endTime: string;
    shiftName: string | null;
  }[];
  promotions: {
    code: string;
    priceVnd: number;
    startsAt: string;
    expiresAt: string;
  }[];
};

const weekdayLabels: Record<string, string> = {
  MONDAY: "Thứ 2",
  TUESDAY: "Thứ 3",
  WEDNESDAY: "Thứ 4",
  THURSDAY: "Thứ 5",
  FRIDAY: "Thứ 6",
  SATURDAY: "Thứ 7",
  SUNDAY: "Chủ nhật",
};

const employmentLabels: Record<string, string> = {
  FULL_TIME: "Toàn thời gian",
};

const workScheduleLabels: Record<string, string> = {
  FULL_TIME: "Toàn thời gian",
  PART_TIME: "Bán thời gian",
};

const verificationLabels: Record<string, string> = {
  VERIFIED: "Đã xác minh",
  PENDING: "Chờ xác minh",
  REJECTED: "Bị từ chối",
};

export function ModerationPanel() {
  const qc = useQueryClient();
  const [rejectId, setRejectId] = useState<string | null>(null);
  const [detailId, setDetailId] = useState<string | null>(null);
  const [reason, setReason] = useState("");

  const { data, isLoading, isError } = useQuery({
    queryKey: ["moderation", "pending"],
    queryFn: async () => {
      const { data } = await api.get<{ items: PendingJob[] }>(
        "/jobs/moderation/pending",
      );
      return data.items;
    },
  });

  const details = useQuery({
    queryKey: ["moderation", "details", detailId],
    queryFn: async () => {
      const { data } = await api.get<PendingJobDetails>(
        `/jobs/moderation/${detailId}`,
      );
      return data;
    },
    enabled: Boolean(detailId),
  });

  const approve = useMutation({
    mutationFn: (jobId: string) =>
      api.post(`/jobs/moderation/${jobId}/approve`),
    onSuccess: () => {
      toast.success("Đã duyệt tin");
      setDetailId(null);
      void qc.invalidateQueries({ queryKey: ["moderation", "pending"] });
    },
    onError: () => toast.error("Duyệt thất bại"),
  });

  const reject = useMutation({
    mutationFn: ({ jobId, reason }: { jobId: string; reason: string }) =>
      api.post(`/jobs/moderation/${jobId}/reject`, { reason }),
    onSuccess: () => {
      toast.success("Đã từ chối tin");
      setRejectId(null);
      setReason("");
      void qc.invalidateQueries({ queryKey: ["moderation", "pending"] });
    },
    onError: () => toast.error("Từ chối thất bại"),
  });

  return (
    <div>
      {isLoading && <p className="text-slate-500">Đang tải hàng đợi...</p>}
      {isError && (
        <p className="text-red-600">Không tải được danh sách chờ duyệt.</p>
      )}
      {!isLoading && !isError && data?.length === 0 && (
        <p className="text-slate-500">Không có tin chờ duyệt.</p>
      )}
      <ul className="space-y-4">
        {data?.map((job) => (
          <li
            key={job.jobId}
            className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
          >
            <p className="font-semibold">{job.title}</p>
            <p className="text-sm text-slate-600">
              {job.company?.companyName} · {job.location} · {job.jobType}
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => setDetailId(job.jobId)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-violet-200 px-3 py-1.5 text-sm font-semibold text-violet-800 hover:bg-violet-50"
              >
                <Eye aria-hidden className="h-4 w-4" />
                Xem chi tiết
              </button>
              <button
                type="button"
                disabled={approve.isPending}
                onClick={() => approve.mutate(job.jobId)}
                className="rounded-lg bg-emerald-600 px-3 py-1.5 text-sm text-white hover:bg-emerald-700 disabled:opacity-60"
              >
                Duyệt
              </button>
              <button
                type="button"
                onClick={() => setRejectId(job.jobId)}
                className="rounded-lg border border-red-300 px-3 py-1.5 text-sm text-red-700 hover:bg-red-50"
              >
                Từ chối
              </button>
            </div>
            {rejectId === job.jobId && (
              <div className="mt-3 space-y-2">
                <textarea
                  rows={2}
                  placeholder="Lý do từ chối"
                  className="w-full rounded-lg border px-3 py-2 text-sm"
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                />
                <button
                  type="button"
                  disabled={reject.isPending || !reason.trim()}
                  onClick={() =>
                    reject.mutate({ jobId: job.jobId, reason: reason.trim() })
                  }
                  className="flex items-center gap-2 rounded-lg bg-red-600 px-3 py-1.5 text-sm text-white disabled:opacity-60"
                >
                  {reject.isPending && <Loader2 className="h-3 w-3 animate-spin" />}
                  Xác nhận từ chối
                </button>
              </div>
            )}
          </li>
        ))}
      </ul>

      {detailId && (
        <div
          className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/60 p-3 backdrop-blur-sm sm:p-6"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setDetailId(null);
          }}
        >
          <section
            role="dialog"
            aria-modal="true"
            aria-labelledby="moderation-detail-title"
            className="flex max-h-[90dvh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl"
          >
            <header className="flex items-center justify-between gap-4 border-b border-slate-200 px-5 py-4 sm:px-7">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-violet-700">
                  Hồ sơ kiểm duyệt
                </p>
                <h2 id="moderation-detail-title" className="mt-1 text-lg font-bold text-slate-900">
                  {details.data?.title ?? "Chi tiết tin tuyển dụng"}
                </h2>
              </div>
              <button
                type="button"
                aria-label="Đóng chi tiết"
                onClick={() => setDetailId(null)}
                className="grid h-9 w-9 shrink-0 place-items-center rounded-full text-slate-500 hover:bg-slate-100 hover:text-slate-900"
              >
                <X aria-hidden className="h-5 w-5" />
              </button>
            </header>

            <div className="min-h-0 flex-1 overflow-y-auto px-5 py-5 sm:px-7">
              {details.isPending ? (
                <p className="flex items-center gap-2 py-10 text-sm text-slate-500">
                  <Loader2 aria-hidden className="h-4 w-4 animate-spin" />
                  Đang tải nội dung tin…
                </p>
              ) : details.isError || !details.data ? (
                <p className="py-8 text-sm text-red-700" role="alert">
                  Không tải được tin. Tin có thể đã được xử lý hoặc không còn tồn tại.
                </p>
              ) : (
                <div className="space-y-6 text-sm text-slate-700">
                  <div className="grid gap-3 rounded-xl bg-violet-50/70 p-4 sm:grid-cols-2 lg:grid-cols-3">
                    <DetailItem label="Công ty" value={details.data.company.companyName} />
                    <DetailItem label="Trạng thái xác minh" value={verificationLabels[details.data.company.verificationStatus] ?? details.data.company.verificationStatus} />
                    <DetailItem label="Ngành nghề" value={details.data.category.categoryName} />
                    <DetailItem label="Địa điểm" value={[details.data.streetAddress, details.data.ward, details.data.district, details.data.province, details.data.location].filter(Boolean).join(", ")} />
                    <DetailItem label="Hình thức" value={employmentLabels[details.data.employmentType] ?? details.data.employmentType} />
                    <DetailItem label="Thời gian làm việc" value={details.data.workScheduleType ? (workScheduleLabels[details.data.workScheduleType] ?? details.data.workScheduleType) : "Chưa cung cấp"} />
                    <DetailItem label="Loại tin" value={details.data.jobType} />
                    <DetailItem label="Mức lương" value={formatSalary(details.data.salaryMin, details.data.salaryMax, details.data.salaryCurrency)} />
                    <DetailItem label="Kinh nghiệm" value={details.data.experienceLevel || "Không yêu cầu"} />
                    <DetailItem label="Số lượng tuyển" value={`${details.data.quantity} người`} />
                    <DetailItem label="Đăng tin" value={details.data.isPaid || details.data.quotaConsumed ? "Đã thanh toán / dùng lượt miễn phí" : "Chưa ghi nhận thanh toán"} />
                    <DetailItem label="Ngày gửi duyệt" value={new Date(details.data.updatedAt).toLocaleString("vi-VN")} />
                    {details.data.company.city && <DetailItem label="Thành phố công ty" value={details.data.company.city} />}
                    {details.data.company.website && <DetailItem label="Website công ty" value={details.data.company.website} link />}
                  </div>

                  {details.data.company.description && (
                    <DetailSection title="Giới thiệu công ty">
                      {details.data.company.description}
                    </DetailSection>
                  )}
                  <DetailSection title="Mô tả công việc">{details.data.description}</DetailSection>
                  <DetailSection title="Yêu cầu ứng viên">{details.data.requirements}</DetailSection>
                  {details.data.benefits && (
                    <DetailSection title="Quyền lợi">{details.data.benefits}</DetailSection>
                  )}
                  {details.data.schedules.length > 0 && (
                    <div>
                      <h3 className="font-semibold text-slate-900">Lịch làm việc</h3>
                      <ul className="mt-2 grid gap-2 sm:grid-cols-2">
                        {details.data.schedules.map((schedule, index) => (
                          <li key={`${schedule.dayOfWeek}-${schedule.startTime}-${index}`} className="rounded-lg border border-slate-200 px-3 py-2">
                            {weekdayLabels[schedule.dayOfWeek] ?? schedule.dayOfWeek}: {schedule.startTime}–{schedule.endTime}
                            {schedule.shiftName ? ` · ${schedule.shiftName}` : ""}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {details.data.promotions.length > 0 && (
                    <div>
                      <h3 className="font-semibold text-slate-900">Gói quảng bá đã chọn</h3>
                      <ul className="mt-2 flex flex-wrap gap-2">
                        {details.data.promotions.map((promotion) => (
                          <li key={promotion.code} className="rounded-full bg-amber-50 px-3 py-1 text-xs font-medium text-amber-900">
                            {promotionLabel(promotion.code)} · {formatVND(promotion.priceVnd)}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </div>

            {details.data && (
              <footer className="flex flex-wrap justify-end gap-2 border-t border-slate-200 bg-slate-50 px-5 py-4 sm:px-7">
                <button
                  type="button"
                  onClick={() => {
                    setDetailId(null);
                    setRejectId(details.data.jobId);
                    setReason("");
                  }}
                  className="rounded-lg border border-red-300 px-4 py-2 text-sm font-semibold text-red-700 hover:bg-red-50"
                >
                  Từ chối
                </button>
                <button
                  type="button"
                  disabled={approve.isPending}
                  onClick={() => approve.mutate(details.data.jobId)}
                  className="inline-flex items-center gap-2 rounded-lg bg-emerald-700 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-800 disabled:opacity-60"
                >
                  {approve.isPending && <Loader2 aria-hidden className="h-4 w-4 animate-spin" />}
                  Duyệt tin
                </button>
              </footer>
            )}
          </section>
        </div>
      )}
    </div>
  );
}

function DetailItem({
  label,
  value,
  link = false,
}: {
  label: string;
  value: string;
  link?: boolean;
}) {
  return (
    <div className="min-w-0">
      <p className="text-xs text-slate-500">{label}</p>
      {link ? (
        <a href={value} target="_blank" rel="noreferrer" className="mt-0.5 block break-all font-medium text-violet-800 underline">
          {value}
        </a>
      ) : (
        <p className="mt-0.5 break-words font-medium text-slate-900">{value}</p>
      )}
    </div>
  );
}

function DetailSection({ title, children }: { title: string; children: string }) {
  return (
    <section>
      <h3 className="font-semibold text-slate-900">{title}</h3>
      <p className="mt-2 whitespace-pre-wrap leading-relaxed text-slate-700">{children}</p>
    </section>
  );
}

function formatSalary(min: string | number | null, max: string | number | null, currency: string) {
  const fmt = (value: string | number) =>
    new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 0 }).format(Number(value));
  if (min == null && max == null) return "Thỏa thuận";
  if (min != null && max != null) return `${fmt(min)}–${fmt(max)} ${currency}`;
  if (min != null) return `Từ ${fmt(min)} ${currency}`;
  return `Đến ${fmt(max!)} ${currency}`;
}

function promotionLabel(code: string) {
  const labels: Record<string, string> = {
    TOP_LISTING: "Đẩy tin lên đầu",
    HIGHLIGHT: "Làm nổi bật tin",
    FEATURED: "Tin nổi bật trang chủ",
  };
  return labels[code] ?? code;
}
