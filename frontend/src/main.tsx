import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  RouterProvider,
  createRootRoute,
  createRoute,
  createRouter,
  lazyRouteComponent,
} from "@tanstack/react-router";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Layout } from "./components/Layout";
import { Import } from "./pages/Import";
import { Marker } from "./pages/Marker";
import { Overview } from "./pages/Overview";
import { Reports } from "./pages/Reports";
import { Share } from "./pages/Share";
import { Timeline } from "./pages/Timeline";
import { EditView, NewView } from "./pages/ViewEditor";
import { YourData } from "./pages/YourData";
import "./styles.css";

const rootRoute = createRootRoute({ component: Layout });
const routeTree = rootRoute.addChildren([
  createRoute({
    getParentRoute: () => rootRoute,
    path: "/",
    component: Overview,
    // ?view=<id> focuses the overview on one view's markers.
    validateSearch: (search: Record<string, unknown>): { view?: number } => {
      const view = Number(search.view);
      return Number.isInteger(view) && view > 0 ? { view } : {};
    },
  }),
  createRoute({ getParentRoute: () => rootRoute, path: "/timeline", component: Timeline }),
  createRoute({ getParentRoute: () => rootRoute, path: "/data", component: YourData }),
  createRoute({ getParentRoute: () => rootRoute, path: "/share", component: Share }),
  createRoute({ getParentRoute: () => rootRoute, path: "/views/new", component: NewView }),
  createRoute({ getParentRoute: () => rootRoute, path: "/views/$viewId", component: EditView }),
  createRoute({ getParentRoute: () => rootRoute, path: "/import", component: Import }),
  createRoute({ getParentRoute: () => rootRoute, path: "/reports", component: Reports }),
  // The review page carries the PDF viewer, so it loads on demand.
  createRoute({
    getParentRoute: () => rootRoute,
    path: "/reports/$reportId",
    component: lazyRouteComponent(() => import("./pages/ReportReview"), "ReportReview"),
  }),
  createRoute({ getParentRoute: () => rootRoute, path: "/markers/$key", component: Marker }),
]);

const router = createRouter({ routeTree });

declare module "@tanstack/react-router" {
  interface Register {
    router: typeof router;
  }
}

const queryClient = new QueryClient({ defaultOptions: { queries: { staleTime: 30_000, retry: 1 } } });

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </StrictMode>,
);
