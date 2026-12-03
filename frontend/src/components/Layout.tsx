import { Link, Outlet, useNavigate } from "@tanstack/react-router";
import { Button, Wordmark } from "./ui";

const NAV = [
  { to: "/", label: "Overview" },
  { to: "/reports", label: "Reports" },
  { to: "/timeline", label: "Timeline" },
  { to: "/share", label: "For your doctor" },
  { to: "/data", label: "Your data" },
] as const;

export function Layout() {
  const navigate = useNavigate();
  return (
    <div className="min-h-screen bg-ivory text-ink">
      <header className="border-b border-line">
        <div className="mx-auto flex max-w-[1200px] flex-wrap items-center justify-between gap-x-8 gap-y-1 px-5 py-3 sm:justify-start sm:px-8">
          <Wordmark />
          {/* On phones the links take their own row under the wordmark and button. */}
          <nav aria-label="Main" className="order-last flex w-full flex-wrap gap-x-6 sm:order-none sm:w-auto sm:flex-1">
            {NAV.map((item) => (
              <Link
                key={item.to}
                to={item.to}
                activeOptions={{ exact: item.to === "/" }}
                className="border-b-2 border-transparent py-2.5 text-sm text-muted no-underline hover:text-ink"
                activeProps={{ className: "!border-clay !text-ink" }}
              >
                {item.label}
              </Link>
            ))}
          </nav>
          <Button onClick={() => navigate({ to: "/import" })}>Import report</Button>
        </div>
      </header>
      <main className="mx-auto flex max-w-[1200px] flex-col gap-7 px-5 py-10 sm:px-8">
        <Outlet />
      </main>
    </div>
  );
}
