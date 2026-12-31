export type SuperAdminUser = {
  id: string;
  username: string;
  first_name: string;
  last_name: string;
  email: string;
};

export type SuperAdminSession = {
  user: SuperAdminUser;
  role: string;
  permissions: string[];
  landing_path: string;
};

export type SuperAdminNavItem = {
  id: string;
  title: string;
  href: string;
  permission: string;
  module: string;
};

export type SuperAdminNavGroup = {
  id: string;
  title: string | null;
  items: SuperAdminNavItem[];
};

export type SuperAdminNavigation = {
  groups: SuperAdminNavGroup[];
};

export type SuperAdminPlaceholderMetric = {
  key: string;
  label: string;
  value: number | null;
  status: "not_connected" | "ready" | "connected";
  href?: string;
};

export type SuperAdminLifecycleStep = {
  step: number;
  key: string;
  label: string;
};

export type SuperAdminOverview = {
  metrics: SuperAdminPlaceholderMetric[];
  queues: SuperAdminPlaceholderMetric[];
  lifecycle: SuperAdminLifecycleStep[];
  performance: SuperAdminPlaceholderMetric[];
  revenue: SuperAdminPlaceholderMetric[];
};

export type SuperAdminModuleAccess = {
  module: string;
  title: string;
  permission: string;
  status: "not_implemented" | "implemented";
};
