import { Link, Outlet } from 'react-router-dom';
import { Moon, Sun, ArrowRight } from 'lucide-react';
import { Logo } from '@/components/brand/Logo';
import { Button } from '@/components/ui/Primitives';
import { useAuthStore } from '@/store/authStore';
import { useUiStore } from '@/store/uiStore';

export function PublicLayout() {
  const { theme, toggleTheme } = useUiStore();
  const { user } = useAuthStore();

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-[#060913] dark:text-slate-100">
      <header className="ciq-glass sticky top-0 z-40 border-b border-slate-200/70 bg-white/80 dark:border-slate-800/70 dark:bg-[#060913]/80">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link to="/">
            <Logo />
          </Link>
          <nav className="hidden items-center gap-7 text-sm font-medium text-slate-600 md:flex dark:text-slate-300">
            <a href="/#features" className="hover:text-indigo-600 dark:hover:text-indigo-400">Features</a>
            <a href="/#how-it-works" className="hover:text-indigo-600 dark:hover:text-indigo-400">How It Works</a>
            <a href="/#pricing" className="hover:text-indigo-600 dark:hover:text-indigo-400">Pricing</a>
            <a href="/#faq" className="hover:text-indigo-600 dark:hover:text-indigo-400">FAQ</a>
            <Link to="/explore" className="hover:text-indigo-600 dark:hover:text-indigo-400">Explore Jobs</Link>
          </nav>
          <div className="flex items-center gap-2.5">
            <button
              onClick={toggleTheme}
              aria-label="Toggle theme"
              className="flex h-9 w-9 items-center justify-center rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-100 dark:border-slate-800 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            {user ? (
              <Link to="/dashboard">
                <Button size="sm">
                  Dashboard <ArrowRight className="h-3.5 w-3.5" />
                </Button>
              </Link>
            ) : (
              <>
                <Link to="/login" className="hidden sm:block">
                  <Button variant="ghost" size="sm">Sign in</Button>
                </Link>
                <Link to="/register">
                  <Button size="sm">Get Started</Button>
                </Link>
              </>
            )}
          </div>
        </div>
      </header>
      <main>
        <Outlet />
      </main>
    </div>
  );
}
