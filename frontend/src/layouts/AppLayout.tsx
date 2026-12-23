import { useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  LayoutDashboard,
  FileSearch,
  ShieldCheck,
  Briefcase,
  Target,
  Map,
  MessageSquareCode,
  KanbanSquare,
  UserCircle,
  Settings,
  Shield,
  Moon,
  Sun,
  Bell,
  LogOut,
  Menu,
  X,
  ChevronLeft,
  ChevronRight,
  GraduationCap,
  Award,
} from 'lucide-react';
import { Logo } from '@/components/brand/Logo';
import { Badge } from '@/components/ui/Primitives';
import { useAuthStore } from '@/store/authStore';
import { useUiStore } from '@/store/uiStore';
import { api } from '@/services/api';
import { cn, formatDate } from '@/utils/cn';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/resume', label: 'Resume Analyzer', icon: FileSearch },
  { to: '/ats', label: 'ATS Checker', icon: ShieldCheck },
  { to: '/jobs', label: 'Job Matches', icon: Briefcase },
  { to: '/skills', label: 'Skill Gap', icon: Target },
  { to: '/roadmap', label: 'Roadmap', icon: Map },
  { to: '/interview', label: 'Interview Prep', icon: MessageSquareCode },
  { to: '/applications', label: 'Applications', icon: KanbanSquare },
  { to: '/profile', label: 'Profile', icon: UserCircle },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export function AppLayout() {
  const { user, refreshToken, clearSession } = useAuthStore();
  const { theme, toggleTheme, sidebarCollapsed, toggleSidebar, mobileMenuOpen, setMobileMenuOpen, pushToast } = useUiStore();
  const [notifOpen, setNotifOpen] = useState(false);
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { data: notifData } = useQuery({
    queryKey: ['notifications'],
    queryFn: () =>
      api.get<{ items: { id: string; title: string; message: string; is_read: boolean; created_at: string }[]; unread_count: number }>(
        '/notifications'
      ),
    enabled: Boolean(user),
    refetchInterval: 60000,
  });

  const markAllRead = useMutation({
    mutationFn: () => api.patch('/notifications/read-all'),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  });

  const handleLogout = async () => {
    try {
      await api.post('/auth/logout', { refresh_token: refreshToken });
    } catch {
      // Clear local session regardless
    }
    clearSession();
    queryClient.clear();
    pushToast({ title: 'Signed out', variant: 'info' });
    navigate('/login');
  };

  const navItems = user?.role === 'admin'
    ? [...NAV_ITEMS, { to: '/admin', label: 'Admin Panel', icon: Shield }]
    : NAV_ITEMS;

  const sidebarContent = (isMobile = false) => (
    <div className="flex h-full flex-col">
      <div className={cn('flex h-16 items-center border-b border-slate-200/70 px-4 dark:border-slate-800/70', sidebarCollapsed && !isMobile ? 'justify-center' : 'justify-between')}>
        <Link to="/dashboard" onClick={() => setMobileMenuOpen(false)}>
          <Logo compact={sidebarCollapsed && !isMobile} />
        </Link>
        {isMobile ? (
          <button onClick={() => setMobileMenuOpen(false)} className="rounded-lg p-1.5 text-slate-400 hover:text-white">
            <X className="h-5 w-5" />
          </button>
        ) : (
          <button
            onClick={toggleSidebar}
            className="hidden h-7 w-7 items-center justify-center rounded-lg border border-slate-200 text-slate-500 hover:bg-slate-100 lg:flex dark:border-slate-800 dark:text-slate-400 dark:hover:bg-slate-800"
            aria-label="Collapse sidebar"
          >
            {sidebarCollapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        )}
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto p-3">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setMobileMenuOpen(false)}
              title={sidebarCollapsed && !isMobile ? item.label : undefined}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all',
                  sidebarCollapsed && !isMobile && 'justify-center px-2',
                  isActive
                    ? 'bg-gradient-to-r from-indigo-600/10 to-violet-600/10 text-indigo-700 ring-1 ring-indigo-500/20 dark:from-indigo-500/20 dark:to-violet-500/15 dark:text-indigo-300 dark:ring-indigo-400/25'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800/70 dark:hover:text-slate-100'
                )
              }
            >
              <Icon className="h-[18px] w-[18px] shrink-0" />
              {(!sidebarCollapsed || isMobile) && <span className="truncate">{item.label}</span>}
            </NavLink>
          );
        })}
      </nav>

      <div className="border-t border-slate-200/70 p-3 dark:border-slate-800/70">
        {(!sidebarCollapsed || isMobile) && user && (
          <div className="mb-2.5 rounded-xl bg-slate-50 p-3 dark:bg-slate-900/70">
            <p className="truncate text-sm font-semibold text-slate-900 dark:text-white">{user.full_name}</p>
            <p className="truncate text-xs text-slate-500 dark:text-slate-400">{user.email}</p>
            <div className="mt-2 flex items-center gap-1.5">
              <Badge variant={user.user_category === 'student' ? 'indigo' : 'violet'}>
                {user.user_category === 'student' ? (
                  <>
                    <GraduationCap className="h-3 w-3" /> Student / Fresher
                  </>
                ) : (
                  <>
                    <Award className="h-3 w-3" /> Experienced
                  </>
                )}
              </Badge>
            </div>
          </div>
        )}
        <button
          onClick={handleLogout}
          className={cn(
            'flex w-full cursor-pointer items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium text-slate-600 transition hover:bg-rose-50 hover:text-rose-600 dark:text-slate-400 dark:hover:bg-rose-500/10 dark:hover:text-rose-400',
            sidebarCollapsed && !isMobile && 'justify-center px-2'
          )}
        >
          <LogOut className="h-[18px] w-[18px] shrink-0" />
          {(!sidebarCollapsed || isMobile) && <span>Sign out</span>}
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900 dark:bg-[#060913] dark:text-slate-100">
      {/* Desktop sidebar */}
      <aside
        className={cn(
          'hidden shrink-0 border-r border-slate-200/80 bg-white transition-all duration-200 lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col dark:border-slate-800/80 dark:bg-[#0a0f1d]',
          sidebarCollapsed ? 'lg:w-[72px]' : 'lg:w-64'
        )}
      >
        {sidebarContent(false)}
      </aside>

      {/* Mobile drawer */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-950/60 backdrop-blur-sm" onClick={() => setMobileMenuOpen(false)} />
          <aside className="relative z-10 flex h-full w-72 flex-col bg-white dark:bg-[#0a0f1d]">
            {sidebarContent(true)}
          </aside>
        </div>
      )}

      {/* Main area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="ciq-glass sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200/70 bg-white/80 px-4 sm:px-6 dark:border-slate-800/70 dark:bg-[#060913]/80">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="flex h-9 w-9 items-center justify-center rounded-xl border border-slate-200 text-slate-600 lg:hidden dark:border-slate-800 dark:text-slate-300"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden text-xs font-medium text-slate-500 sm:block dark:text-slate-400">
              AI Career Intelligence Workspace
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={toggleTheme}
              aria-label="Toggle theme"
              className="flex h-9 w-9 cursor-pointer items-center justify-center rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-100 dark:border-slate-800 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            <div className="relative">
              <button
                onClick={() => setNotifOpen((o) => !o)}
                aria-label="Notifications"
                className="relative flex h-9 w-9 cursor-pointer items-center justify-center rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-100 dark:border-slate-800 dark:text-slate-300 dark:hover:bg-slate-800"
              >
                <Bell className="h-4 w-4" />
                {(notifData?.unread_count ?? 0) > 0 && (
                  <span className="absolute top-1.5 right-1.5 h-2 w-2 rounded-full bg-indigo-500" />
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-2xl border border-slate-200 bg-white p-3 shadow-xl dark:border-slate-800 dark:bg-[#0c1222]">
                  <div className="mb-2 flex items-center justify-between px-1">
                    <span className="text-xs font-semibold text-slate-900 dark:text-white">Notifications</span>
                    <button
                      onClick={() => markAllRead.mutate()}
                      className="text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                    >
                      Mark all read
                    </button>
                  </div>
                  <div className="max-h-64 space-y-1.5 overflow-y-auto">
                    {notifData?.items?.length ? (
                      notifData.items.map((n) => (
                        <div
                          key={n.id}
                          className={cn(
                            'rounded-xl p-2.5 text-xs',
                            n.is_read ? 'bg-slate-50/60 dark:bg-slate-900/40' : 'bg-indigo-50/70 dark:bg-indigo-500/10'
                          )}
                        >
                          <p className="font-semibold text-slate-900 dark:text-white">{n.title}</p>
                          <p className="mt-0.5 text-slate-500 dark:text-slate-400">{n.message}</p>
                          <p className="mt-1 text-[10px] text-slate-400">{formatDate(n.created_at)}</p>
                        </div>
                      ))
                    ) : (
                      <p className="py-6 text-center text-xs text-slate-400">You&apos;re all caught up.</p>
                    )}
                  </div>
                </div>
              )}
            </div>

            <Link
              to="/profile"
              className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-600 to-violet-600 text-xs font-bold text-white shadow-sm"
              title={user?.full_name}
            >
              {(user?.full_name || 'U')
                .split(' ')
                .map((p) => p[0])
                .join('')
                .slice(0, 2)
                .toUpperCase()}
            </Link>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
