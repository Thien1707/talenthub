"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Eye, ExternalLink, Loader2, X } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { api } from "@/lib/api/client";

type CompanyRow = {
  companyId: string;
  companyName: string;
  city?: string | null;
  user?: { email: string; fullName: string; phone?: string | null };
};

type CompanyDetails = {
  companyId: string;
  companyName: string;
  taxCode: string | null;
  industry: string | null;
  companySize: string | null;
  website: string | null;
  description: string | null;
  address: string | null;
  city: string | null;
  verificationStatus: string;
  createdAt: string;
  logoAsset: { secureUrl: string } | null;
  user: { email: string; fullName: string; phone: string | null };
};

export function CompanyVerificationPanel() {
  const qc = useQueryClient();
  const [viewingCompanyId, setViewingCompanyId] = useState<string | null>(null);

  const { data, isLoading, isError } = useQuery({
    queryKey: ["admin", "companies-pending"],
    queryFn: async () => {
      const { data } = await api.get<CompanyRow[]>(
        "/admin/companies/pending-verification",
      );
      return data;
    },
  });

  const details = useQuery({
    queryKey: ["admin", "company-verification-details", viewingCompanyId],
    queryFn: async () => {
      const { data } = await api.get<CompanyDetails>(
        `/admin/companies/${viewingCompanyId}/pending-verification`,
      );
      return data;
    },
    enabled: Boolean(viewingCompanyId),
  });

  const verify = useMutation({
    mutationFn: ({
      companyId,
      status,
    }: {
      companyId: string;
      status: "VERIFIED" | "REJECTED";
    }) =>
      api.post(`/admin/companies/${companyId}/verify`, {
        status,
        note:
          status === "REJECTED"
            ? "Hồ sơ chưa đủ thông tin xác minh."
            : undefined,
      }),
    onSuccess: (_, variables) => {
      toast.success(
        variables.status === "VERIFIED"
          ? "Đã xác minh công ty"
          : "Đã từ chối hồ sơ công ty",
      );
      setViewingCompanyId(null);
      void qc.invalidateQueries({ queryKey: ["admin", "companies-pending"] });
      void qc.invalidateQueries({ queryKey: ["admin", "staff-dashboard"] });
    },
    onError: () => toast.error("Không thể cập nhật hồ sơ xác minh"),
  });

  if (isLoading) return <p className="text-slate-600">Đang tải...</p>;
  if (isError) {
    return <p className="text-red-700">Không tải được danh sách công ty chờ xác minh.</p>;
  }
  if (!data?.length) {
    return <p className="text-slate-600">Không có công ty chờ xác minh.</p>;
  }

  return (
    <>
      <ul className="space-y-3">
        {data.map((company) => (
          <li
            key={company.companyId}
            className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center sm:justify-between"
          >
            <div className="min-w-0">
              <p className="font-semibold text-slate-900">{company.companyName}</p>
              <p className="mt-1 break-words text-sm text-slate-600">
                {company.user?.fullName} · {company.user?.email}
                {company.city ? ` · ${company.city}` : ""}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => setViewingCompanyId(company.companyId)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-violet-200 px-3 py-2 text-sm font-semibold text-violet-800 hover:bg-violet-50"
              >
                <Eye aria-hidden className="h-4 w-4" />
                Xem hồ sơ
              </button>
              <button
                type="button"
                disabled={verify.isPending}
                className="rounded-lg bg-emerald-700 px-3 py-2 text-sm font-semibold text-white hover:bg-emerald-800 disabled:opacity-60"
                onClick={() =>
                  verify.mutate({ companyId: company.companyId, status: "VERIFIED" })
                }
              >
                Xác minh
              </button>
              <button
                type="button"
                disabled={verify.isPending}
                className="rounded-lg border border-red-300 px-3 py-2 text-sm font-semibold text-red-700 hover:bg-red-50 disabled:opacity-60"
                onClick={() =>
                  verify.mutate({ companyId: company.companyId, status: "REJECTED" })
                }
              >
                Từ chối
              </button>
            </div>
          </li>
        ))}
      </ul>

      {viewingCompanyId && (
        <div
          className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/60 p-3 backdrop-blur-sm sm:p-6"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setViewingCompanyId(null);
          }}
        >
          <section
            role="dialog"
            aria-modal="true"
            aria-labelledby="company-review-title"
            className="flex max-h-[90dvh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl"
          >
            <header className="flex items-center justify-between gap-4 border-b border-slate-200 px-5 py-4 sm:px-7">
              <div className="flex min-w-0 items-center gap-3">
                {details.data?.logoAsset?.secureUrl ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={details.data.logoAsset.secureUrl}
                    alt=""
                    className="h-12 w-12 shrink-0 rounded-xl border border-slate-200 object-cover"
                  />
                ) : null}
                <div className="min-w-0">
                  <p className="text-xs font-semibold uppercase tracking-wide text-violet-700">
                    Hồ sơ chờ xác minh
                  </p>
                  <h2 id="company-review-title" className="mt-1 truncate text-lg font-bold text-slate-900">
                    {details.data?.companyName ?? "Chi tiết công ty"}
                  </h2>
                </div>
              </div>
              <button
                type="button"
                aria-label="Đóng hồ sơ"
                onClick={() => setViewingCompanyId(null)}
                className="grid h-9 w-9 shrink-0 place-items-center rounded-full text-slate-500 hover:bg-slate-100 hover:text-slate-900"
              >
                <X aria-hidden className="h-5 w-5" />
              </button>
            </header>

            <div className="min-h-0 flex-1 overflow-y-auto px-5 py-5 sm:px-7">
              {details.isPending ? (
                <p className="flex items-center gap-2 py-10 text-sm text-slate-500">
                  <Loader2 aria-hidden className="h-4 w-4 animate-spin" />
                  Đang tải hồ sơ công ty…
                </p>
              ) : details.isError || !details.data ? (
                <p className="py-8 text-sm text-red-700" role="alert">
                  Không tải được hồ sơ. Công ty có thể đã được xử lý hoặc không còn chờ xác minh.
                </p>
              ) : (
                <div className="space-y-6">
                  <div className="grid gap-4 rounded-xl bg-violet-50/70 p-4 sm:grid-cols-2">
                    <ProfileField label="Người đại diện / tài khoản" value={details.data.user.fullName} />
                    <ProfileField label="Email đăng ký" value={details.data.user.email} />
                    <ProfileField label="Số điện thoại" value={details.data.user.phone || "Chưa cung cấp"} />
                    <ProfileField label="Mã số thuế" value={details.data.taxCode || "Chưa cung cấp"} />
                    <ProfileField label="Ngành nghề" value={details.data.industry || "Chưa cung cấp"} />
                    <ProfileField label="Quy mô công ty" value={details.data.companySize || "Chưa cung cấp"} />
                    <ProfileField label="Địa chỉ" value={[details.data.address, details.data.city].filter(Boolean).join(", ") || "Chưa cung cấp"} />
                    <ProfileField label="Ngày gửi hồ sơ" value={new Date(details.data.createdAt).toLocaleString("vi-VN")} />
                    <div className="sm:col-span-2">
                      <p className="text-xs text-slate-500">Website</p>
                      {details.data.website ? (
                        <a
                          href={toExternalUrl(details.data.website)}
                          target="_blank"
                          rel="noreferrer"
                          className="mt-1 inline-flex items-center gap-1 break-all font-medium text-violet-800 underline"
                        >
                          {details.data.website}
                          <ExternalLink aria-hidden className="h-3.5 w-3.5 shrink-0" />
                        </a>
                      ) : (
                        <p className="mt-1 font-medium text-slate-900">Chưa cung cấp</p>
                      )}
                    </div>
                  </div>
                  <section>
                    <h3 className="font-semibold text-slate-900">Giới thiệu công ty</h3>
                    <p className="mt-2 whitespace-pre-wrap leading-relaxed text-slate-700">
                      {details.data.description || "Công ty chưa cung cấp nội dung giới thiệu."}
                    </p>
                  </section>
                </div>
              )}
            </div>

            {details.data && (
              <footer className="flex flex-wrap justify-end gap-2 border-t border-slate-200 bg-slate-50 px-5 py-4 sm:px-7">
                <button
                  type="button"
                  disabled={verify.isPending}
                  onClick={() =>
                    verify.mutate({ companyId: details.data.companyId, status: "REJECTED" })
                  }
                  className="rounded-lg border border-red-300 px-4 py-2 text-sm font-semibold text-red-700 hover:bg-red-50 disabled:opacity-60"
                >
                  Từ chối hồ sơ
                </button>
                <button
                  type="button"
                  disabled={verify.isPending}
                  onClick={() =>
                    verify.mutate({ companyId: details.data.companyId, status: "VERIFIED" })
                  }
                  className="inline-flex items-center gap-2 rounded-lg bg-emerald-700 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-800 disabled:opacity-60"
                >
                  {verify.isPending && <Loader2 aria-hidden className="h-4 w-4 animate-spin" />}
                  Xác minh công ty
                </button>
              </footer>
            )}
          </section>
        </div>
      )}
    </>
  );
}

function ProfileField({ label, value }: { label: string; value: string }) {
  return (
    <div className="min-w-0">
      <p className="text-xs text-slate-500">{label}</p>
      <p className="mt-1 break-words font-medium text-slate-900">{value}</p>
    </div>
  );
}

function toExternalUrl(value: string) {
  return /^https?:\/\//i.test(value) ? value : `https://${value}`;
}
