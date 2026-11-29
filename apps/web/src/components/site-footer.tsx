"use client";

import Link from "next/link";
import {
  ArrowUp,
  ChevronRight,
  Mail,
  Send,
  Sparkles,
  Youtube,
} from "lucide-react";

const exploreLinks = [
  ["Việc làm", "/viec-lam"],
  ["Tạo CV", "/sinh-vien/cv"],
  ["Blog nghề nghiệp", "/blog"],
  ["Câu hỏi thường gặp", "/ho-tro"],
] as const;

const accountLinks = [
  ["Đăng ký", "/dang-ky"],
  ["Đăng nhập", "/dang-nhap"],
  ["Doanh nghiệp", "/dang-ky?role=company"],
  ["Trung tâm trợ giúp", "/ho-tro"],
] as const;

function FooterLinkList({
  title,
  links,
}: {
  title: string;
  links: readonly (readonly [string, string])[];
}) {
  return (
    <nav aria-label={title} className="min-w-0">
      <h2 className="footer-script-title font-hand text-[1.65rem] font-semibold leading-none text-[#c9bcff]">
        {title}
      </h2>
      <ul className="mt-5 space-y-2.5 text-sm text-white/85">
        {links.map(([label, href]) => (
          <li key={label}>
            <Link
              href={href}
              className="group inline-flex items-center gap-1.5 font-medium transition-colors hover:text-[#d8caff]"
            >
              {label}
              <ChevronRight
                aria-hidden
                className="h-3.5 w-3.5 text-white/55 transition-transform group-hover:translate-x-1 group-hover:text-[#c9bcff]"
              />
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}

export function SiteFooter() {
  return (
    <footer className="th-footer relative isolate mt-auto overflow-hidden bg-[#1e191b] px-6 pb-5 pt-14 text-[#f5eff7] sm:pt-16">
      <svg
        aria-hidden
        className="pointer-events-none absolute -top-7 left-0 -z-10 h-10 w-full fill-[#1e191b]"
        viewBox="0 0 1440 40"
        preserveAspectRatio="none"
      >
        <path d="M0 19C190 33 345 28 520 20c220-10 348-17 533-4 166 12 267 18 387 5v19H0V19Z" />
      </svg>
      <div
        aria-hidden
        className="pointer-events-none absolute -left-28 -top-24 -z-10 h-64 w-80 rounded-full bg-[#8b72be]/30 blur-[80px]"
      />
      <div
        aria-hidden
        className="pointer-events-none absolute -right-28 -top-24 -z-10 h-64 w-80 rounded-full bg-[#c077b6]/20 blur-[85px]"
      />
      <div
        aria-hidden
        className="pointer-events-none absolute -bottom-32 -left-24 -z-10 h-56 w-[32rem] rounded-full bg-[#66518b]/20 blur-[75px]"
      />

      <div className="mx-auto grid max-w-7xl grid-cols-1 gap-x-8 gap-y-10 sm:grid-cols-2 lg:grid-cols-12 lg:gap-y-8">
        <section className="lg:col-span-3 lg:border-r lg:border-white/15 lg:pr-8">
          <Link href="/" className="inline-flex items-center gap-3 rounded-lg focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#c9bcff]">
            <span className="grid h-12 w-12 place-items-center rounded-xl border border-white/25 bg-white/5 shadow-[0_0_22px_rgb(139_114_190_/_0.2)]">
              <Sparkles aria-hidden className="h-6 w-6 text-white" />
            </span>
            <span className="text-[1.65rem] font-bold tracking-tight text-white">
              TalentHub
            </span>
          </Link>
          <p className="mt-3 text-sm font-semibold text-white">
            Kết nối tài năng, kiến tạo tương lai
          </p>
          <p className="mt-2 max-w-sm text-xs leading-[1.75] text-[#d7cfd7]">
            TalentHub là nền tảng tuyển dụng trực tuyến giúp ứng viên dễ dàng tìm
            kiếm việc làm và nhà tuyển dụng tìm kiếm nhân tài phù hợp.
          </p>
          <div className="mt-5 flex items-center gap-3" aria-label="Mạng xã hội">
            <a href="https://www.facebook.com/" aria-label="Facebook" className="grid h-8 w-8 place-items-center rounded-full bg-white/90 text-[#1e191b] transition hover:-translate-y-0.5 hover:bg-white">
              <span aria-hidden className="text-base font-extrabold leading-none">f</span>
            </a>
            <a href="https://www.linkedin.com/" aria-label="LinkedIn" className="grid h-8 w-8 place-items-center rounded-full bg-white/90 text-[#1e191b] transition hover:-translate-y-0.5 hover:bg-white">
              <span aria-hidden className="text-[11px] font-extrabold leading-none">in</span>
            </a>
            <a href="https://www.youtube.com/" aria-label="YouTube" className="grid h-8 w-8 place-items-center rounded-full bg-white/90 text-[#1e191b] transition hover:-translate-y-0.5 hover:bg-white">
              <span aria-hidden className="text-base font-extrabold leading-none">y</span>
            </a>
            <a href="https://zalo.me/" aria-label="Zalo" className="grid h-8 w-8 place-items-center rounded-full bg-white/90 text-[10px] font-extrabold text-[#1e191b] transition hover:-translate-y-0.5 hover:bg-white">
              <span aria-hidden className="text-base font-extrabold leading-none">z</span>
            </a>
            <a href="https://telegram.org/" aria-label="Telegram" className="grid h-8 w-8 place-items-center rounded-full bg-white/90 text-[#1e191b] transition hover:-translate-y-0.5 hover:bg-white">
              <span aria-hidden className="text-base font-extrabold leading-none">t</span>
            </a>
          </div>
        </section>

        <section className="lg:col-span-5 lg:border-r lg:border-white/15 lg:px-2 lg:pr-10">
          <div className="flex items-center gap-3">
            <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-[#8b72be]/35 text-[#d7c8ff]">
              <Mail aria-hidden className="h-5 w-5" />
            </span>
            <div className="relative">
              <h2 className="footer-subscribe-title text-lg font-bold text-white tracking-tight">Đăng ký nhận thông tin</h2>
              <span aria-hidden className="absolute -right-5 -top-1 h-4 w-4 rotate-[28deg]">
                <i className="absolute left-1/2 top-0 h-2.5 w-[2px] -translate-x-1/2 rounded-full bg-[#c9bcff]" />
                <i className="absolute right-0 top-1 h-[2px] w-2.5 rotate-[-25deg] rounded-full bg-[#c9bcff]" />
                <i className="absolute bottom-0 left-0 h-2 w-[2px] rotate-[-35deg] rounded-full bg-[#c9bcff]" />
              </span>
            </div>
          </div>
          <p className="ml-12 mt-2 text-xs text-[#d7cfd7]">
            Nhận ngay thông báo việc làm mới nhất từ TalentHub
          </p>
          <form
            className="mt-4 flex max-w-[31rem] items-center rounded-full bg-white p-1.5 shadow-lg shadow-black/10"
            onSubmit={(event) => event.preventDefault()}
          >
            <Mail aria-hidden className="ml-3 h-4 w-4 shrink-0 text-[#867d88]" />
            <input
              aria-label="Email của bạn"
              type="email"
              placeholder="Nhập email của bạn"
              className="min-w-0 flex-1 bg-transparent px-3 py-2 text-sm text-[#332c35] outline-none placeholder:text-[#8d858f]"
            />
            <button
              type="submit"
              className="shrink-0 rounded-full bg-[#8b72be] px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#7c62b0] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#c9bcff]"
            >
              Đăng ký
            </button>
          </form>
        </section>

        <div className="lg:col-span-2 lg:border-r lg:border-white/15 lg:pr-4">
          <FooterLinkList title="Khám phá" links={exploreLinks} />
        </div>
        <div className="lg:col-span-2">
          <FooterLinkList title="Tài khoản" links={accountLinks} />
        </div>
      </div>

      <div className="mx-auto mt-8 flex max-w-7xl flex-col gap-4 border-t border-white/15 pt-5 text-xs text-[#c9c0cc] md:flex-row md:items-center md:justify-between">
        <p>© 2026 TalentHub. Tất cả quyền được bảo lưu.</p>
        <div className="flex flex-wrap items-center justify-center gap-x-2.5 gap-y-2 md:justify-end">
          <Link href="/dieu-khoan" className="transition-colors hover:text-white">Điều khoản sử dụng</Link>
          <span aria-hidden className="text-white/40">|</span>
          <Link href="/chinh-sach-bao-mat" className="transition-colors hover:text-white">Chính sách bảo mật</Link>
          <span aria-hidden className="text-white/40">|</span>
          <Link href="/lien-he" className="transition-colors hover:text-white">Liên hệ</Link>
          <button
            type="button"
            aria-label="Lên đầu trang"
            onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
            className="ml-2 grid h-9 w-9 place-items-center rounded-full bg-white/15 text-white transition-colors hover:bg-white/25 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#c9bcff]"
          >
            <ArrowUp aria-hidden className="h-4 w-4" />
          </button>
        </div>
      </div>
    </footer>
  );
}
