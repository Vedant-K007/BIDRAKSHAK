# BidRakshak AI — Frontend Architecture (`docs/FRONTEND_ARCHITECTURE.md`)

- **Framework:** React 18 + TypeScript + Vite 6
- **Styling:** Tailwind CSS (`#10243A` deep navy sidebar, `#2563EB` primary blue, `#0891B2` cyan accent, `#F5F7FA` neutral background, `#FFFFFF` cards, `#172B4D` primary text, `#64748B` muted text, `#E2E8F0` borders)
- **Routing:** React Router v6 (`BrowserRouter`, `ProtectedRoute` redirecting unauthenticated users to `/login`)
- **Server State:** TanStack Query v5 (`QueryClient`, query caching, automatic invalidation on mutations)
- **Forms & Validation:** React Hook Form + Zod (`@hookform/resolvers/zod`)
- **HTTP Client:** Centralized Axios instance (`src/services/apiClient.ts`) with JWT Bearer injection and automatic 401 refresh-token rotation

