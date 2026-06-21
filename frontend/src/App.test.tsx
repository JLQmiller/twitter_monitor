import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import App from "./App";

vi.mock("./routes/Dashboard", () => ({ default: () => <h1>Dashboard</h1> }));
vi.mock("./routes/Accounts", () => ({ default: () => <h1>Monitored Handles</h1> }));
vi.mock("./routes/Settings", () => ({ default: () => <h1>Settings</h1> }));
vi.mock("./routes/Posts", () => ({ default: () => <h1>Posts</h1> }));
vi.mock("./routes/Reports", () => ({ default: () => <h1>Reports</h1> }));
vi.mock("./routes/System", () => ({ default: () => <h1>System</h1> }));

function renderAt(path: string) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("App routes", () => {
  it("renders dashboard without a system login route", () => {
    renderAt("/dashboard");
    expect(screen.getByRole("heading", { name: "Dashboard" })).toBeVisible();
    expect(screen.queryByText("Sign in")).not.toBeInTheDocument();
  });

  it("renders monitored handles directly", () => {
    renderAt("/accounts");
    expect(screen.getByRole("heading", { name: "Monitored Handles" })).toBeVisible();
  });

  it("renders settings directly", () => {
    renderAt("/settings");
    expect(screen.getByRole("heading", { name: "Settings" })).toBeVisible();
  });
});
