"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, MessageSquare, X } from "lucide-react";
import { useState } from "react";
import { useAuth } from "@/components/auth-provider";
import { NotificationsBell } from "@/components/notifications/notifications-bell";
import { TalentHubLogo } from "@/components/ui/talenthub-logo";
import { UserAccountMenu } from "@/components/user-account-menu";

function navClass(active: boolean) {
  return active ? "nav-link nav-link-active" : "nav-link";
}

function mobileNavClass(active: boolean) {
  return active
    ? "mobile-nav-link bg-violet-100/90 text-slate-900"
    : "mobile-nav-link";
}

export function SiteHeader() {
  const pathname = usePathname();
  const { user, loading } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  const isActive = (href: string) =>
    href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`);

  const closeMobile = () => setMobileOpen(false);

  const studentDesktopLinks = (
    <>
      <Link href="/sinh-vien/cv" className={navClass(isActive("/sinh-vien/cv"))}>
        CV
      </Link>
      <Link href="/sinh-vien/ung-tuyen" className={navClass(isActive("/sinh-vien/ung-tuyen"))}>
        Ứng tuyển
      </Link>
      <Link href="/sinh-vien/viec-da-luu" className={navClass(isActive("/sinh-vien/viec-da-luu"))}>
        Đã lưu
      </Link>
    </>
  );

  return (
    <header className="th-site-header">
      <div className="flex h-16 w-full items-center justify-between gap-4 px-4 sm:px-6">
        <TalentHubLogo />

        <nav
          className="hidden items-center gap-0.5 lg:flex"
          aria-label="Điều hướng chính"
        >
          <Link href="/viec-lam" className={navClass(isActive("/viec-lam"))}>
            Việc làm
          </Link>
          {!loading && user?.role === "STUDENT" && studentDesktopLinks}
          {!loading && user?.role === "COMPANY" && (
            <>
              <Link
                href="/cong-ty/tin-tuyen-dung"
                className={navClass(isActive("/cong-ty/tin-tuyen-dung"))}
              >
                Tin tuyển dụng
              </Link>
              <Link
                href="/cong-ty/ho-so"
                className={navClass(isActive("/cong-ty/ho-so"))}
              >
                Hồ sơ DN
              </Link>
            </>
          )}
          {!loading && (user?.role === "STAFF" || user?.role === "SUPER_ADMIN") && (
            <Link
              href="/staff/tin-cho-duyet"
              className={navClass(isActive("/staff/tin-cho-duyet"))}
            >
              Duyệt tin
            </Link>
          )}
          {!loading && (user?.role === "SUPER_ADMIN") && (
            <Link
              href="/admin/tong-quan"
              className={navClass(isActive("/admin/tong-quan"))}
            >
              Bảng điều khiển
            </Link>
          )}
        </nav>

        <div className="flex items-center gap-1.5 pr-12 sm:gap-2 sm:pr-14">
          {!loading && !user && (
            <Link
              href="/dang-nhap"
              className="font-hand hidden text-2xl font-bold leading-none text-slate-800 hover:text-violet-700 sm:inline"
            >
              Đăng nhập
            </Link>
          )}
          {!loading && user && (
            <>
              <Link
                href="/tin-nhan"
                className="icon-button relative hidden sm:grid"
                aria-label="Tin nhắn"
              >
                <MessageSquare className="h-5 w-5" />
              </Link>
              <div className="hidden sm:block">
                <NotificationsBell />
              </div>
            </>
          )}
          <UserAccountMenu />
          <button
            type="button"
            className="icon-button lg:hidden"
            onClick={() => setMobileOpen((o) => !o)}
            aria-label={mobileOpen ? "Đóng menu" : "Mở menu"}
            aria-expanded={mobileOpen}
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="border-t border-[var(--color-border)] bg-[color-mix(in_srgb,var(--color-surface)_92%,transparent)] px-5 py-4 backdrop-blur-md lg:hidden">
          <nav className="grid gap-1" aria-label="Điều hướng di động">
            <Link
              href="/viec-lam"
              className={mobileNavClass(isActive("/viec-lam"))}
              onClick={closeMobile}
            >
              Việc làm
            </Link>
            {!loading && user?.role === "STUDENT" && (
              <>
                <Link
                  href="/sinh-vien/cv"
                  className={mobileNavClass(isActive("/sinh-vien/cv"))}
                  onClick={closeMobile}
                >
                  CV
                </Link>
                <Link
                  href="/sinh-vien/ung-tuyen"
                  className={mobileNavClass(isActive("/sinh-vien/ung-tuyen"))}
                  onClick={closeMobile}
                >
                  Ứng tuyển
                </Link>
                <Link
                  href="/sinh-vien/viec-da-luu"
                  className={mobileNavClass(isActive("/sinh-vien/viec-da-luu"))}
                  onClick={closeMobile}
                >
                  Việc đã lưu
                </Link>
              </>
            )}
            {!loading && user?.role === "COMPANY" && (
              <>
                <Link
                  href="/cong-ty/tin-tuyen-dung"
                  className={mobileNavClass(isActive("/cong-ty/tin-tuyen-dung"))}
                  onClick={closeMobile}
                >
                  Tin tuyển dụng
                </Link>
                <Link
                  href="/cong-ty/ho-so"
                  className={mobileNavClass(isActive("/cong-ty/ho-so"))}
                  onClick={closeMobile}
                >
                  Hồ sơ doanh nghiệp
                </Link>
              </>
            )}
            {!loading && user && (
              <>
                <Link
                  href="/tin-nhan"
                  className={mobileNavClass(isActive("/tin-nhan"))}
                  onClick={closeMobile}
                >
                  Tin nhắn
                </Link>
                <div className="py-2 sm:hidden">
                  <NotificationsBell />
                </div>
                {(user.role === "STAFF" || user.role === "SUPER_ADMIN") && (
                  <Link
                    href="/staff/tin-cho-duyet"
                    className={mobileNavClass(isActive("/staff/tin-cho-duyet"))}
                    onClick={closeMobile}
                  >
                    Duyệt tin
                  </Link>
                )}
              </>
            )}
            {!loading && !user && (
              <>
                <Link
                  href="/dang-nhap"
                  className={mobileNavClass(isActive("/dang-nhap"))}
                  onClick={closeMobile}
                >
                  Đăng nhập
                </Link>
                <Link
                  href="/dang-ky"
                  className={mobileNavClass(isActive("/dang-ky"))}
                  onClick={closeMobile}
                >
                  Đăng ký
                </Link>
              </>
            )}
          </nav>
        </div>
      )}
    </header>
  );
}
