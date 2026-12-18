import {
  Component,
  useCallback,
  useEffect,
  useRef,
  useState,
  Suspense,
} from "react";
import {
  Link,
  NavLink,
  Outlet,
  useLocation,
  useNavigate,
} from "react-router-dom";
import { api, isBackendUnavailable } from "../api";
import { APP_NAME, APP_BASE, projectPath, ROUTES } from "../paths";
import { ErrorDetails } from "../ErrorDetails";
import { AppContext } from "./AppContext";
import "../App.css";

const navigation = [
  { label: "Home", to: ROUTES.home, end: true, icon: "home" },
  { label: "New reel", to: ROUTES.newReel, icon: "new" },
  { label: "Schedule", to: ROUTES.schedule, icon: "schedule" },
  { label: "Analytics", to: ROUTES.analytics, icon: "analytics" },
];
const label = (value) => (value || "unknown").replaceAll("_", " ");
const requestMessage = (error) =>
  [502, 503, 504].includes(error?.status) || !error?.status
    ? "Can't reach the Cloutsown backend. Start it from the backend folder: python -m uvicorn api.main:app --reload --port 8000"
    : `Request failed (${error.status}): ${error.message}`;

function Icon({ name }) {
  const shapes = {
    home: (
      <>
        <path d="m3 10 9-7 9 7" />
        <path d="M5 9v11h14V9M9 20v-7h6v7" />
      </>
    ),
    new: (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="M12 7v10M7 12h10" />
      </>
    ),
    schedule: (
      <>
        <rect x="3" y="5" width="18" height="16" rx="2" />
        <path d="M16 3v4M8 3v4M3 10h18" />
      </>
    ),
    analytics: (
      <>
        <path d="M4 19V5M4 19h17M7 15l4-5 3 2 5-7" />
      </>
    ),
  };
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      width="19"
      height="19"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {shapes[name]}
    </svg>
  );
}

class PageErrorBoundary extends Component {
  state = { failed: false, error: null, info: null };

  static getDerivedStateFromError(error) {
    return { failed: true, error };
  }
  componentDidCatch(error, info) {
    this.setState({ info });
    console.error("Studio page render failed", error, info.componentStack);
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <section className="page-crash" role="alert">
        <h1>Something went wrong on this page</h1>
        <p>You can go back to Home or reload this page.</p>
        <ErrorDetails
          error={this.state.error}
          componentStack={this.state.info?.componentStack}
        />
        <div>
          <Link className="primary button-link" to={ROUTES.home}>
            Go home
          </Link>
          <button onClick={() => window.location.reload()}>Reload page</button>
        </div>
      </section>
    );
  }
}

export function AppLayout() {
  const [drawer, setDrawer] = useState(false);
  const [projects, setProjects] = useState([]);
  const [projectsLoading, setProjectsLoading] = useState(true);
  const [health, setHealth] = useState(null);
  const [healthLoading, setHealthLoading] = useState(true);
  const [job, setJob] = useState({ state: "idle" });
  const [schedule, setSchedule] = useState([]);
  const [filter, setFilter] = useState("All");
  const [provider, setProvider] = useState("gemini");
  const [form, setForm] = useState({ genre: "", idea: "", summary: "" });
  const [analytics, setAnalytics] = useState(null);
  const [suggestions, setSuggestions] = useState(null);
  const [error, setError] = useState(null);
  const [offline, setOffline] = useState(false);
  const [retryAttempt, setRetryAttempt] = useState(0);
  const [retryToken, setRetryToken] = useState(0);
  const [scheduleError, setScheduleError] = useState("");
  const [analyticsError, setAnalyticsError] = useState("");
  const [suggestionsError, setSuggestionsError] = useState("");
  const [projectDetail, setProjectDetail] = useState(null);
  const [projectLoading, setProjectLoading] = useState(false);
  const [projectError, setProjectError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [suggestionLoading, setSuggestionLoading] = useState(false);
  const [ideaLoading, setIdeaLoading] = useState(false);
  const [ideaError, setIdeaError] = useState("");
  const [editing, setEditing] = useState(false);
  const menuButton = useRef(null);
  const firstDrawerItem = useRef(null);
  const offlineRef = useRef(false);
  const retryDelay = useRef(2000);
  const refreshInFlight = useRef(null);
  const location = useLocation();
  const navigate = useNavigate();
  const busy = job.state === "running";

  const refresh = useCallback(() => {
    if (refreshInFlight.current) return refreshInFlight.current;
    const operation = (async () => {
      const settle = (promise, onSuccess, onSettled) =>
        promise.then(
          (value) => {
            onSuccess(value);
            onSettled();
            return { status: "fulfilled", value };
          },
          (reason) => {
            onSettled();
            return { status: "rejected", reason };
          },
        );
      const [list, checks, current] = await Promise.all([
        settle(
          api.projects(),
          (value) => setProjects(Array.isArray(value) ? value : []),
          () => setProjectsLoading(false),
        ),
        settle(
          api.health(),
          (value) =>
            setHealth(value && typeof value === "object" ? value : null),
          () => setHealthLoading(false),
        ),
        settle(
          api.job(),
          (value) =>
            setJob(
              value && typeof value === "object" ? value : { state: "idle" },
            ),
          () => {},
        ),
      ]);
      const failures = [list, checks, current].filter(
        (result) => result.status === "rejected",
      );
      if (failures.length) {
        const unavailableFailure = failures.find((result) =>
          isBackendUnavailable(result.reason),
        );
        const failed = unavailableFailure || failures[0];
        setError(failed.reason);
        const unavailable = Boolean(unavailableFailure);
        offlineRef.current = unavailable;
        setOffline(unavailable);
        if (unavailable) setRetryAttempt((attempt) => attempt + 1);
      } else {
        setError(null);
        offlineRef.current = false;
        setOffline(false);
        retryDelay.current = 2000;
      }
    })();
    refreshInFlight.current = operation;
    return operation.finally(() => {
      if (refreshInFlight.current === operation) refreshInFlight.current = null;
    });
  }, []);

  const reportError = useCallback((requestError) => {
    setError(requestError);
    const unavailable = isBackendUnavailable(requestError);
    if (unavailable) {
      offlineRef.current = true;
      setOffline(true);
      setRetryAttempt((attempt) => attempt + 1);
    }
  }, []);

  const retryNow = useCallback(() => {
    retryDelay.current = 2000;
    setRetryAttempt((attempt) => attempt + 1);
    setRetryToken((token) => token + 1);
    refresh();
  }, [refresh]);

  const dismissError = useCallback(() => {
    setError(null);
    setIdeaError("");
    setSuggestionsError("");
    setScheduleError("");
    setAnalyticsError("");
    setProjectError(null);
  }, []);

  const loadSchedule = useCallback(async () => {
    try {
      const value = await api.schedule();
      setSchedule(Array.isArray(value) ? value : []);
      setScheduleError("");
    } catch (requestError) {
      setScheduleError(requestError.message);
      reportError(requestError);
    }
  }, [reportError]);

  const loadProject = useCallback(
    async (id) => {
      setProjectLoading(true);
      setProjectError(null);
      try {
        const next = await api.project(id);
        const safe = next && typeof next === "object" ? next : null;
        setProjectDetail(safe);
        return safe;
      } catch (requestError) {
        setProjectDetail(null);
        setProjectError(requestError);
        if (requestError.status !== 404) reportError(requestError);
        return null;
      } finally {
        setProjectLoading(false);
      }
    },
    [reportError],
  );

  useEffect(() => {
    refresh();
  }, [refresh]);
  useEffect(() => {
    if (!busy || offline) return undefined;
    let stopped = false;
    let timer;
    const poll = async () => {
      await refresh();
      if (!stopped && !offlineRef.current)
        timer = window.setTimeout(poll, 2000);
    };
    timer = window.setTimeout(poll, 2000);
    return () => {
      stopped = true;
      window.clearTimeout(timer);
    };
  }, [busy, offline, refresh]);
  useEffect(() => {
    if (!offline) return undefined;
    const delay = retryDelay.current;
    const timer = window.setTimeout(() => {
      retryDelay.current = Math.min(delay * 2, 30000);
      refresh();
    }, delay);
    return () => window.clearTimeout(timer);
  }, [offline, retryAttempt, refresh]);
  useEffect(() => {
    if (!drawer) return undefined;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    firstDrawerItem.current?.focus();
    return () => {
      document.body.style.overflow = previous;
    };
  }, [drawer]);
  useEffect(() => {
    const onKeyDown = (event) => {
      if (event.key === "Escape" && drawer) {
        setDrawer(false);
        menuButton.current?.focus();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [drawer]);

  const visible = useCallback(
    (item) => {
      if (item.status === "invalid") return filter === "All";
      if (filter === "Needs approval") return Boolean(item.needs_action);
      if (filter === "In progress")
        return (
          !item.needs_action &&
          !["video_approved", "posted"].includes(item.status)
        );
      if (filter === "Ready to post") return item.status === "video_approved";
      if (filter === "Scheduled") return item.status === "scheduled";
      if (filter === "Posted") return item.status === "posted";
      return true;
    },
    [filter],
  );

  function openProject(id) {
    const from = `${location.pathname}${location.search}${location.hash}`;
    setProjectDetail(null);
    setProjectError(null);
    navigate(projectPath(id), { state: { from } });
  }

  async function perform(id, path, method = "POST", body) {
    setError(null);
    try {
      await api.action(id, path, method, body);
      await refresh();
      await loadSchedule();
      if (projectDetail?.id === id) await loadProject(id);
    } catch (requestError) {
      reportError(requestError);
    }
  }

  async function createReel(event) {
    event.preventDefault();
    setIdeaLoading(true);
    setIdeaError("");
    try {
      await api.create({ ...form, provider });
      setForm({ genre: "", idea: "", summary: "" });
      await refresh();
      navigate(ROUTES.home);
    } catch (requestError) {
      setIdeaError(requestError.message);
      reportError(requestError);
    } finally {
      setIdeaLoading(false);
    }
  }

  async function makeSuggestions() {
    setSuggestionLoading(true);
    setSuggestionsError("");
    try {
      const value = await api.generateSuggestions(provider);
      setSuggestions(
        value && typeof value === "object"
          ? { ...value, ideas: Array.isArray(value.ideas) ? value.ideas : [] }
          : { ideas: [] },
      );
    } catch (requestError) {
      setSuggestionsError(requestError.message);
      reportError(requestError);
    } finally {
      setSuggestionLoading(false);
    }
  }

  const loadSavedSuggestions = useCallback(async () => {
    setSuggestionsError("");
    try {
      const value = await api.suggestions();
      setSuggestions(
        value && typeof value === "object"
          ? { ...value, ideas: Array.isArray(value.ideas) ? value.ideas : [] }
          : { ideas: [] },
      );
    } catch (requestError) {
      setSuggestionsError(requestError.message);
      reportError(requestError);
    }
  }, [reportError]);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setAnalyticsError("");
    try {
      const value = await api.analytics();
      setAnalytics(value && typeof value === "object" ? value : null);
    } catch (requestError) {
      setAnalyticsError(requestError.message);
      reportError(requestError);
    } finally {
      setLoading(false);
    }
  }, [reportError]);

  async function saveScript(event, draft) {
    event.preventDefault();
    await perform(projectDetail.id, "script", "PUT", draft);
    setEditing(false);
  }

  const context = {
    analytics,
    analyticsError,
    busy,
    createReel,
    dismissError,
    drawer,
    error,
    filter,
    form,
    health,
    healthLoading,
    ideaError,
    ideaLoading,
    job,
    loadAnalytics,
    loadProject,
    loadSavedSuggestions,
    loadSchedule,
    loading,
    makeSuggestions,
    openProject,
    offline,
    perform,
    projectDetail,
    projectError,
    projectLoading,
    projects,
    projectsLoading,
    provider,
    refresh,
    reportError,
    retryNow,
    retryToken,
    saveScript,
    schedule,
    scheduleError,
    setAnalyticsError,
    setDrawer,
    setError,
    setFilter,
    setForm,
    setProjectDetail,
    setProvider,
    setSuggestions,
    setSuggestionsError,
    suggestions,
    suggestionsError,
    suggestionLoading,
    visible,
    editing,
    setEditing,
  };
  const isProjectRoute = location.pathname.startsWith(`${APP_BASE}/project/`);
  const jobText = busy
    ? `Working: ${label(job.step || "working")}`
    : job.state === "failed"
      ? `Failed: ${label(job.failed_station)}`
      : "";

  return (
    <AppContext.Provider value={context}>
      <div className="app-shell">
        <header className="topbar">
          <button
            ref={menuButton}
            className="icon-button"
            aria-label="Open navigation"
            aria-expanded={drawer}
            onClick={() => setDrawer(true)}
          >
            <svg aria-hidden="true" viewBox="0 0 24 24">
              <path d="M4 6h16M4 12h16M4 18h16" />
            </svg>
          </button>
          <Link className="brand" to={ROUTES.home}>
            {APP_NAME}
          </Link>
          <span className="topbar-spacer" />
          {jobText && (
            <button
              className={`job-pill ${job.state === "failed" ? "failed" : ""}`}
              title={jobText}
              onClick={() =>
                job.state === "failed" &&
                document
                  .getElementById("job-error")
                  ?.scrollIntoView({ block: "center" })
              }
            >
              {busy && <i className="spinner" />}
              <span className="job-label">{jobText}</span>
            </button>
          )}
          <span className="local-pill" role="img" aria-label="Local workspace">
            <span aria-hidden="true">â—</span>
            <span className="local-label">Local workspace</span>
          </span>
        </header>
        {drawer && (
          <div
            className="drawer-overlay"
            onMouseDown={(event) => {
              if (event.target === event.currentTarget) {
                setDrawer(false);
                menuButton.current?.focus();
              }
            }}
          >
            <aside className="drawer" aria-label="Main navigation">
              <div className="drawer-heading">
                {APP_NAME}
                <button
                  className="icon-button"
                  aria-label="Close navigation"
                  onClick={() => {
                    setDrawer(false);
                    menuButton.current?.focus();
                  }}
                >
                  Ã—
                </button>
              </div>
              <nav>
                {navigation.map((item, index) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.end}
                    ref={index === 0 ? firstDrawerItem : undefined}
                    className={({ isActive }) => (isActive ? "active" : "")}
                    onClick={() => {
                      setDrawer(false);
                      menuButton.current?.focus();
                    }}
                  >
                    <Icon name={item.icon} />
                    {item.label}
                  </NavLink>
                ))}
              </nav>
              <div className="health-summary">
                <b>Workspace health</b>
                {health ? (
                  <>
                    <span>
                      {health.ffmpeg ? "âœ“" : "â—‹"} FFmpeg Â·{" "}
                      {health.ffprobe ? "âœ“" : "â—‹"} ffprobe
                    </span>
                    <span>
                      {health.gemini_key ? "âœ“" : "â—‹"} Gemini Â·{" "}
                      {health.groq_key ? "âœ“" : "â—‹"} Groq
                    </span>
                  </>
                ) : (
                  <span>
                    {healthLoading ? "Checking tools…" : "Checks unavailable"}
                  </span>
                )}
              </div>
            </aside>
          </div>
        )}
        <main className="shell">
          {error && (
            <div className="error" role="alert">
              <span>
                {offline
                  ? "Can't reach the Cloutsown backend. Start it from the backend folder: python -m uvicorn api.main:app --reload --port 8000"
                  : requestMessage(error)}
              </span>
              <div>
                {(offline ||
                  !error.status ||
                  [502, 503, 504].includes(error.status)) && (
                  <button onClick={retryNow}>Retry</button>
                )}
                <button onClick={dismissError}>Dismiss</button>
              </div>
            </div>
          )}
          {job.state === "failed" && (
            <div id="job-error" className="error" role="alert">
              <b>
                {label(job.failed_station)} failed: {job.error}
              </b>
            </div>
          )}
          {health &&
            (!health.ffmpeg ||
              !health.ffprobe ||
              !health.gemini_key ||
              !health.groq_key) && (
              <aside className="setup-banner">
                Setup needed: {!health.ffmpeg && "FFmpeg "}
                {!health.ffprobe && "ffprobe "}
                {!health.gemini_key && "Gemini key "}
                {!health.groq_key && "Groq key"} is missing.
              </aside>
            )}
          <PageErrorBoundary key={location.pathname}>
            <Suspense
              fallback={
                <div
                  className="route-skeleton"
                  aria-busy="true"
                  aria-label="Loading page"
                >
                  <span />
                  <span />
                  <span />
                </div>
              }
            >
              <Outlet context={context} />
            </Suspense>
          </PageErrorBoundary>
        </main>
      </div>
    </AppContext.Provider>
  );
}
