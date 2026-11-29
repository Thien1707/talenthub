"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "@/lib/api/client";
import { formatVND } from "@/lib/format-money";

type FinanceData = {
  range: { from: string; to: string };
  totals: {
    depositedVnd: string;
    serviceRevenueVnd: string;
    walletBalancesVnd: string;
    successfulTopUpCount: number;
  };
  revenueBreakdown: {
    code: string;
    label: string;
    amountVnd: string;
    percent: number;
  }[];
  monthly: {
    month: string;
    depositedVnd: string;
    serviceRevenueVnd: string;
  }[];
};

const chartColors: Record<string, string> = {
  JOB_POST: "#7054d8",
  TOP_LISTING: "#e17ca7",
  HIGHLIGHT: "#e4ad4b",
  FEATURED: "#58a88d",
};

function getDefaultRange() {
  const today = new Date();
  const to = today.toISOString().slice(0, 10);
  const from = new Date(
    Date.UTC(today.getUTCFullYear(), today.getUTCMonth() - 11, 1),
  )
    .toISOString()
    .slice(0, 10);
  return { from, to };
}

function formatMonth(month: string) {
  return new Intl.DateTimeFormat("vi-VN", {
    month: "short",
    year: "2-digit",
    timeZone: "UTC",
  }).format(new Date(`${month}-01T00:00:00.000Z`));
}

function percentage(part: number, total: number) {
  if (!total) return 0;
  return (part / total) * 100;
}

function PieChart({ data }: { data: FinanceData["revenueBreakdown"] }) {
  const [active, setActive] = useState<string | null>(null);
  const total = data.reduce((sum, item) => sum + Number(item.amountVnd), 0);
  const visible = data.filter((item) => Number(item.amountVnd) > 0);
  let angle = -90;

  return (
    <div className="relative mx-auto w-full max-w-[17rem]">
      <svg
        viewBox="0 0 200 200"
        role="img"
        aria-label="Biểu đồ tròn cơ cấu doanh thu dịch vụ TalentHub"
        className="mx-auto w-full overflow-visible"
      >
        {total === 0 ? (
          <circle cx="100" cy="100" r="76" fill="#ebe7f2" />
        ) : (
          visible.map((item) => {
            const value = Number(item.amountVnd);
            const sweep = (value / total) * 360;
            const start = angle;
            const end = angle + sweep;
            angle = end;

            if (visible.length === 1) {
              return (
                <circle
                  key={item.code}
                  cx="100"
                  cy="100"
                  r="76"
                  fill={chartColors[item.code] ?? "#8b75ea"}
                  tabIndex={0}
                  onMouseEnter={() => setActive(item.code)}
                  onMouseLeave={() => setActive(null)}
                  onFocus={() => setActive(item.code)}
                  onBlur={() => setActive(null)}
                >
                  <title>{`${item.label}: ${formatVND(item.amountVnd)} (${item.percent}%)`}</title>
                </circle>
              );
            }

            const startRadians = (start * Math.PI) / 180;
            const endRadians = (end * Math.PI) / 180;
            const x1 = 100 + 76 * Math.cos(startRadians);
            const y1 = 100 + 76 * Math.sin(startRadians);
            const x2 = 100 + 76 * Math.cos(endRadians);
            const y2 = 100 + 76 * Math.sin(endRadians);
            const largeArc = sweep > 180 ? 1 : 0;
            return (
              <path
                key={item.code}
                d={`M 100 100 L ${x1} ${y1} A 76 76 0 ${largeArc} 1 ${x2} ${y2} Z`}
                fill={chartColors[item.code] ?? "#8b75ea"}
                tabIndex={0}
                onMouseEnter={() => setActive(item.code)}
                onMouseLeave={() => setActive(null)}
                onFocus={() => setActive(item.code)}
                onBlur={() => setActive(null)}
              >
                <title>{`${item.label}: ${formatVND(item.amountVnd)} (${item.percent}%)`}</title>
              </path>
            );
          })
        )}
      </svg>
      {active && (
        <div className="pointer-events-none absolute left-1/2 top-2 z-10 -translate-x-1/2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-center text-xs shadow-lg">
          {data
            .filter((item) => item.code === active)
            .map((item) => (
              <div key={item.code}>
                <p className="font-semibold text-slate-900">{item.label}</p>
                <p className="mt-0.5 text-slate-600">
                  {formatVND(item.amountVnd)} · {item.percent}%
                </p>
              </div>
            ))}
        </div>
      )}
      {total === 0 && (
        <p className="pointer-events-none absolute inset-0 grid place-items-center px-8 text-center text-sm text-slate-500">
          Chưa có doanh thu dịch vụ trong khoảng thời gian này
        </p>
      )}
    </div>
  );
}

function MonthlyBarChart({ data }: { data: FinanceData["monthly"] }) {
  const width = 900;
  const height = 290;
  const left = 52;
  const right = 16;
  const top = 18;
  const bottom = 48;
  const plotHeight = height - top - bottom;
  const plotWidth = width - left - right;
  const maxValue = Math.max(
    0,
    ...data.flatMap((month) => [
      Number(month.depositedVnd),
      Number(month.serviceRevenueVnd),
    ]),
  );
  const scaleMax = maxValue || 1;
  const groupWidth = data.length ? plotWidth / data.length : plotWidth;
  const barWidth = Math.min(18, Math.max(5, groupWidth * 0.27));
  const labelStep = Math.max(1, Math.ceil(data.length / 12));

  return (
    <div className="overflow-x-auto">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label="So sánh tiền nạp ví và doanh thu dịch vụ theo tháng"
        className="h-auto min-w-[620px] w-full"
      >
        {[0, 1, 2, 3].map((line) => {
          const y = top + (plotHeight * line) / 3;
          return (
            <g key={line}>
              <line x1={left} x2={width - right} y1={y} y2={y} stroke="#e8e2ee" />
              <text x={left - 8} y={y + 4} textAnchor="end" fill="#8a8190" fontSize="10">
                {formatCompactVnd((scaleMax * (3 - line)) / 3)}
              </text>
            </g>
          );
        })}
        {data.map((month, index) => {
          const deposit = Number(month.depositedVnd);
          const revenue = Number(month.serviceRevenueVnd);
          const monthTotal = deposit + revenue;
          const center = left + groupWidth * (index + 0.5);
          const depositHeight = (deposit / scaleMax) * plotHeight;
          const revenueHeight = (revenue / scaleMax) * plotHeight;
          const xDeposit = center - barWidth - 2;
          const xRevenue = center + 2;
          const baseY = top + plotHeight;
          return (
            <g key={month.month}>
              <rect
                x={xDeposit}
                y={baseY - depositHeight}
                width={barWidth}
                height={depositHeight}
                rx="3"
                fill="#8b75ea"
                tabIndex={0}
              >
                <title>{`Nạp ví ${month.month}: ${formatVND(month.depositedVnd)} (${percentage(deposit, monthTotal).toFixed(1)}% tổng hai khoản trong tháng)`}</title>
              </rect>
              <rect
                x={xRevenue}
                y={baseY - revenueHeight}
                width={barWidth}
                height={revenueHeight}
                rx="3"
                fill="#e17ca7"
                tabIndex={0}
              >
                <title>{`Doanh thu dịch vụ ${month.month}: ${formatVND(month.serviceRevenueVnd)} (${percentage(revenue, monthTotal).toFixed(1)}% tổng hai khoản trong tháng)`}</title>
              </rect>
              {index % labelStep === 0 && (
                <text
                  x={center}
                  y={height - 18}
                  textAnchor="middle"
                  fill="#766d7c"
                  fontSize="10"
                >
                  {formatMonth(month.month)}
                </text>
              )}
            </g>
          );
        })}
      </svg>
    </div>
  );
}

function formatCompactVnd(value: number) {
  if (!Number.isFinite(value) || value <= 0) return "0";
  return new Intl.NumberFormat("vi-VN", {
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(value);
}

function FinanceStat({ label, value }: { label: string; value: string }) {
  return (
    <div className="th-card min-w-0">
      <p className="text-xs leading-relaxed text-slate-600">{label}</p>
      <p className="mt-1 break-words text-lg font-bold text-slate-900 sm:text-xl">
        {value}
      </p>
    </div>
  );
}

export function FinanceAnalytics({ paidOrders }: { paidOrders: number }) {
  const defaultRange = getDefaultRange();
  const [draftFrom, setDraftFrom] = useState(defaultRange.from);
  const [draftTo, setDraftTo] = useState(defaultRange.to);
  const [range, setRange] = useState(defaultRange);
  const rangeIsValid = draftFrom <= draftTo;
  const { data, isLoading, isError } = useQuery({
    queryKey: ["admin", "finance-dashboard", range.from, range.to],
    queryFn: async () => {
      const response = await api.get<FinanceData>("/admin/dashboard/finance", {
        params: range,
      });
      return response.data;
    },
  });

  return (
    <section className="space-y-4" aria-labelledby="finance-dashboard-title">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h2 id="finance-dashboard-title" className="text-xl font-semibold text-slate-900">
            Phân tích tài chính
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Tiền nạp ví được tách biệt với doanh thu dịch vụ TalentHub.
          </p>
        </div>
        <div className="flex flex-wrap items-end gap-2">
          <label className="grid gap-1 text-xs font-semibold text-slate-600">
            Từ ngày
            <input
              type="date"
              className="input-field !w-auto !py-2 text-sm"
              value={draftFrom}
              onChange={(event) => setDraftFrom(event.target.value)}
            />
          </label>
          <label className="grid gap-1 text-xs font-semibold text-slate-600">
            Đến ngày
            <input
              type="date"
              className="input-field !w-auto !py-2 text-sm"
              value={draftTo}
              onChange={(event) => setDraftTo(event.target.value)}
            />
          </label>
          <button
            type="button"
            disabled={!rangeIsValid}
            onClick={() => setRange({ from: draftFrom, to: draftTo })}
            className="button button-primary !px-4 !py-2 disabled:cursor-not-allowed disabled:opacity-50"
          >
            Lọc dữ liệu
          </button>
        </div>
      </div>
      {!rangeIsValid && (
        <p className="text-sm text-red-600" role="alert">
          Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.
        </p>
      )}
      <p className="text-xs text-slate-500">
        Các chỉ số giao dịch và biểu đồ theo khoảng đã chọn; số dư ví là số dư hiện tại.
      </p>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
        <FinanceStat
          label="Tiền NTD đã nạp trong kỳ"
          value={isLoading ? "Đang tải…" : formatVND(data?.totals.depositedVnd)}
        />
        <FinanceStat
          label="Doanh thu dịch vụ TalentHub trong kỳ"
          value={isLoading ? "Đang tải…" : formatVND(data?.totals.serviceRevenueVnd)}
        />
        <FinanceStat
          label="Tổng số dư ví NTD hiện tại"
          value={isLoading ? "Đang tải…" : formatVND(data?.totals.walletBalancesVnd)}
        />
        <FinanceStat
          label="Giao dịch nạp thành công trong kỳ"
          value={isLoading ? "Đang tải…" : String(data?.totals.successfulTopUpCount ?? 0)}
        />
        <FinanceStat label="Đơn đã thanh toán" value={String(paidOrders)} />
      </div>

      {isError ? (
        <div className="th-card text-sm text-red-700" role="alert">
          Không tải được dữ liệu tài chính. Vui lòng thử lại sau.
        </div>
      ) : isLoading || !data ? (
        <div className="th-card text-sm text-slate-500">Đang tải biểu đồ tài chính…</div>
      ) : (
        <div className="grid gap-4 xl:grid-cols-5">
          <section className="th-card space-y-4 xl:col-span-2" aria-labelledby="revenue-mix-title">
            <div>
              <h3 id="revenue-mix-title" className="font-semibold text-slate-900">
                Cơ cấu doanh thu dịch vụ
              </h3>
              <p className="mt-1 text-xs text-slate-500">
                Tỷ lệ tính trên doanh thu dịch vụ, không bao gồm tiền nạp ví.
              </p>
            </div>
            <PieChart data={data.revenueBreakdown} />
            <ul className="space-y-2">
              {data.revenueBreakdown.map((item) => (
                <li key={item.code} className="flex items-start justify-between gap-3 text-xs">
                  <span className="flex min-w-0 items-center gap-2 text-slate-700">
                    <span
                      aria-hidden
                      className="mt-0.5 h-3 w-3 shrink-0 rounded-sm"
                      style={{ backgroundColor: chartColors[item.code] ?? "#8b75ea" }}
                    />
                    <span>{item.label}</span>
                  </span>
                  <span className="shrink-0 text-right text-slate-600">
                    {item.percent}% · {formatVND(item.amountVnd)}
                  </span>
                </li>
              ))}
            </ul>
          </section>

          <section className="th-card space-y-4 xl:col-span-3" aria-labelledby="monthly-finance-title">
            <div>
              <h3 id="monthly-finance-title" className="font-semibold text-slate-900">
                Tiền nạp và doanh thu theo tháng
              </h3>
              <p className="mt-1 text-xs text-slate-500">
                Di chuột lên cột để xem số tiền và tỷ trọng trong tháng.
              </p>
            </div>
            <div className="mb-1 flex flex-wrap gap-x-5 gap-y-2 text-xs text-slate-600">
              <span className="inline-flex items-center gap-2">
                <i aria-hidden className="h-3 w-3 rounded-sm bg-[#8b75ea]" />
                NTD nạp vào ví
              </span>
              <span className="inline-flex items-center gap-2">
                <i aria-hidden className="h-3 w-3 rounded-sm bg-[#e17ca7]" />
                Doanh thu dịch vụ TalentHub
              </span>
            </div>
            <MonthlyBarChart data={data.monthly} />
          </section>
        </div>
      )}
    </section>
  );
}
