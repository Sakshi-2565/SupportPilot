// Demo dataset for SupportPilot. All figures are sample data, anchored to a fixed demo clock.
export const DEMO_NOW = new Date("2026-10-13T09:20:00");
export const ORG = "SupportPilot";
export const WORKSPACE = "IT Service Desk";

export type Category =
  "Network" | "Account & Password" | "VPN" | "Software" | "Hardware" | "System";
export type Priority = "critical" | "high" | "medium" | "low";
export type Status = "new" | "open" | "waiting" | "escalated" | "resolved";

export const CATEGORIES: Category[] = [
  "Network",
  "Account & Password",
  "VPN",
  "Software",
  "Hardware",
  "System",
];
export const PRIORITIES: Priority[] = ["critical", "high", "medium", "low"];
export const STATUSES: Status[] = ["new", "open", "waiting", "escalated", "resolved"];

export const PRIORITY_LABEL: Record<Priority, string> = {
  critical: "Critical",
  high: "High",
  medium: "Medium",
  low: "Low",
};
export const STATUS_LABEL: Record<Status, string> = {
  new: "New",
  open: "Open",
  waiting: "Waiting on requester",
  escalated: "Escalated",
  resolved: "Resolved",
};

export interface Agent {
  id: string;
  name: string;
  initials: string;
  role: string;
  team: string;
}

export const AGENTS: Agent[] = [
  {
    id: "shreyas",
    name: "Shreyas M Shenoy",
    initials: "SM",
    role: "Senior Support Agent",
    team: "Service Desk L2",
  },
  {
    id: "daniel",
    name: "Daniel Okafor",
    initials: "DO",
    role: "Support Agent",
    team: "Service Desk L1",
  },
  {
    id: "priya",
    name: "Priya Raman",
    initials: "PR",
    role: "Network Engineer",
    team: "Infrastructure",
  },
  {
    id: "tomas",
    name: "Tomás Herrera",
    initials: "TH",
    role: "Endpoint Specialist",
    team: "Endpoint & Hardware",
  },
  {
    id: "ines",
    name: "Inês Barros",
    initials: "IB",
    role: "Identity Engineer",
    team: "Identity & Access",
  },
];
export const ME = AGENTS[0]!;
export const agentById = (id: string | null) => AGENTS.find((a) => a.id === id) ?? null;

export interface Article {
  id: string;
  title: string;
  summary: string;
  category: Category;
  platform: "Windows" | "macOS" | "All" | "iOS/Android";
  updated: string; // ISO date
  helpful: number; // % helpful
  views: number;
  owner: string;
  prerequisites: string[];
  steps: string[];
  source: string;
}

export const ARTICLES: Article[] = [
  {
    id: "KB-112",
    title: "Reset an expired Okta password and re-enroll MFA",
    summary:
      "Self-service reset when a password has expired or the account is locked after failed attempts.",
    category: "Account & Password",
    platform: "All",
    updated: "2026-09-28",
    helpful: 91,
    views: 1840,
    owner: "Identity & Access",
    prerequisites: [
      "Access to a registered recovery phone or personal email",
      "Okta Verify installed on a phone",
    ],
    steps: [
      "Go to halden.okta.com and choose “Forgot password?”.",
      "Enter your work email and choose SMS or email recovery.",
      "Set a new password: 14+ characters, not reused from your last 12.",
      "If prompted, remove the old Okta Verify factor and scan the new QR code.",
      "Sign out of Outlook and Teams, then sign back in with the new password.",
    ],
    source: "Confluence · IAM/Runbooks/Password-Reset",
  },
  {
    id: "KB-087",
    title: "GlobalProtect VPN: “Gateway not responding” on macOS",
    summary:
      "Fix connection failures caused by stale certificates or a blocked system extension after macOS updates.",
    category: "VPN",
    platform: "macOS",
    updated: "2026-10-02",
    helpful: 84,
    views: 960,
    owner: "Infrastructure",
    prerequisites: [
      "Admin rights on the Mac or a Self Service session",
      "GlobalProtect 6.2 or newer",
    ],
    steps: [
      "Open System Settings → Privacy & Security and allow the Palo Alto Networks system extension.",
      "Quit GlobalProtect from the menu bar and reopen it.",
      "In Keychain Access, delete expired certificates named “Halden-VPN-Device”.",
      "Run “Refresh VPN Certificate” from Self Service.",
      "Reconnect to the gateway vpn-eu.halden.com.",
    ],
    source: "Confluence · NET/VPN/GlobalProtect-macOS",
  },
  {
    id: "KB-090",
    title: "Request VPN access for contractors and new starters",
    summary: "How managers request VPN group membership and the expected approval timeline.",
    category: "VPN",
    platform: "All",
    updated: "2026-08-14",
    helpful: 77,
    views: 512,
    owner: "Identity & Access",
    prerequisites: ["Manager approval", "Active Okta account"],
    steps: [
      "Manager submits an access request for the group “VPN-Users-EU” in the access portal.",
      "Identity team approves within one business day.",
      "User installs GlobalProtect from Self Service and signs in with Okta.",
    ],
    source: "Confluence · IAM/Access-Requests/VPN",
  },
  {
    id: "KB-064",
    title: "Office Wi‑Fi connects but has no internet access",
    summary: "Diagnose DHCP and captive-portal issues on the HALDEN-CORP SSID.",
    category: "Network",
    platform: "All",
    updated: "2026-09-10",
    helpful: 72,
    views: 1320,
    owner: "Infrastructure",
    prerequisites: ["Device enrolled in device management"],
    steps: [
      "Forget the HALDEN-CORP network and reconnect.",
      "Check that the IP address starts with 10.40. — a 169.254 address indicates a DHCP failure.",
      "Run “Renew network certificate” from Self Service.",
      "If several people on the same floor are affected, escalate to Infrastructure as a possible access point outage.",
    ],
    source: "Confluence · NET/WiFi/No-Internet",
  },
  {
    id: "KB-071",
    title: "Install approved software through Self Service",
    summary:
      "Install licensed applications without admin rights, and request software not yet in the catalog.",
    category: "Software",
    platform: "All",
    updated: "2026-07-30",
    helpful: 88,
    views: 2210,
    owner: "Endpoint & Hardware",
    prerequisites: ["Device enrolled in Intune or Jamf"],
    steps: [
      "Open Company Portal (Windows) or Self Service (macOS).",
      "Search the catalog and choose Install.",
      "If the app is not listed, submit a software request with business justification.",
      "Licensed software requires cost-center approval from your manager.",
    ],
    source: "Confluence · EUC/Software/Self-Service",
  },
  {
    id: "KB-075",
    title: "Adobe Creative Cloud license errors after reassignment",
    summary:
      "Clear cached license tokens when Creative Cloud shows “trial expired” for a licensed user.",
    category: "Software",
    platform: "All",
    updated: "2026-06-18",
    helpful: 69,
    views: 380,
    owner: "Endpoint & Hardware",
    prerequisites: ["Confirmed license assignment in the Adobe Admin Console"],
    steps: [
      "Sign out of Creative Cloud desktop.",
      "Delete the OOBE folder from the Adobe application support directory.",
      "Sign back in with SSO and choose the Halden & Co. profile.",
    ],
    source: "Vendor docs · Adobe Help Center (mirrored)",
  },
  {
    id: "KB-033",
    title: "Laptop will not power on or charge",
    summary: "Triage steps for dead laptops before requesting a hardware swap.",
    category: "Hardware",
    platform: "All",
    updated: "2026-05-22",
    helpful: 81,
    views: 640,
    owner: "Endpoint & Hardware",
    prerequisites: ["Original charger or a known-good USB‑C charger (65W+)"],
    steps: [
      "Connect a known-good charger for 15 minutes and check the charging LED.",
      "Perform a power reset: hold the power button for 15 seconds.",
      "Try a different outlet and remove docks or hubs.",
      "If still unresponsive, book a swap at the IT bar or request a courier swap.",
    ],
    source: "Confluence · EUC/Hardware/No-Power",
  },
  {
    id: "KB-041",
    title: "External monitors not detected through a USB‑C dock",
    summary: "Resolve dock firmware and display driver issues on Dell WD19 docks.",
    category: "Hardware",
    platform: "Windows",
    updated: "2026-09-03",
    helpful: 74,
    views: 870,
    owner: "Endpoint & Hardware",
    prerequisites: ["Dell WD19 or WD22 dock"],
    steps: [
      "Unplug the dock power for 30 seconds.",
      "Install the latest Dell dock firmware from Company Portal.",
      "Update the Intel display driver through Windows Update.",
    ],
    source: "Confluence · EUC/Hardware/Docks",
  },
  {
    id: "KB-120",
    title: "Outlook stuck on “Disconnected” or repeatedly asking for credentials",
    summary: "Repair Outlook profiles and clear cached tokens after a password change.",
    category: "System",
    platform: "Windows",
    updated: "2026-10-06",
    helpful: 86,
    views: 1510,
    owner: "Service Desk L2",
    prerequisites: ["Recent password change or Okta re-enrollment"],
    steps: [
      "Close Outlook and Teams.",
      "Open Credential Manager and remove entries starting with “MicrosoftOffice16”.",
      "Reopen Outlook and sign in when prompted.",
      "If still disconnected, create a new Outlook profile from Mail settings.",
    ],
    source: "Confluence · SD/Runbooks/Outlook-Auth",
  },
  {
    id: "KB-125",
    title: "Windows laptop slow after update: high disk or CPU usage",
    summary: "Identify runaway processes and pending update tasks on managed Windows devices.",
    category: "System",
    platform: "Windows",
    updated: "2026-09-19",
    helpful: 63,
    views: 720,
    owner: "Service Desk L2",
    prerequisites: [],
    steps: [
      "Open Task Manager and sort by CPU and Disk.",
      "Allow pending Windows updates to finish, then restart.",
      "Run “Device health check” from Company Portal and attach the report to the ticket.",
    ],
    source: "Confluence · SD/Runbooks/Slow-Device",
  },
];
export const articleById = (id: string) => ARTICLES.find((a) => a.id === id);

export interface Message {
  id: string;
  kind: "requester" | "agent" | "note" | "system";
  author: string;
  body: string;
  at: string; // ISO
}
export interface Activity {
  id: string;
  kind: "classification" | "assignment" | "agent" | "integration" | "status" | "ai";
  text: string;
  actor: string;
  at: string;
}
export interface Ticket {
  id: string;
  subject: string;
  description: string;
  requester: { name: string; email: string; dept: string; title: string; location: string };
  device: string;
  impact: string;
  attachments: { name: string; size: string }[];
  category: Category;
  priority: Priority;
  status: Status;
  assignee: string | null;
  team: string;
  created: string;
  slaDue: string;
  firstResponseMin: number | null;
  resolvedAt: string | null;
  ai: {
    diagnosis: string;
    nextSteps: string[];
    confidence: number;
    explanation: string;
    articles: string[];
    draft: string;
  };
  steps: { label: string; done: boolean }[];
  jira: { key: string; state: "Synced" | "Pending" | "Error" } | null;
  messages: Message[];
  activity: Activity[];
  resolution: string;
}

const h = (hoursAgo: number) => new Date(DEMO_NOW.getTime() - hoursAgo * 3600_000).toISOString();

const AI_TEMPLATES: Record<Category, Omit<Ticket["ai"], "draft"> & { steps: string[] }> = {
  "Account & Password": {
    diagnosis:
      "Password expired under the 90-day policy; repeated sign-in attempts from cached credentials have locked the Okta account.",
    nextSteps: [
      "Confirm identity via callback to the number in Workday",
      "Unlock the account and send a reset link",
      "Clear cached credentials in Outlook and Teams",
    ],
    confidence: 88,
    explanation:
      "Matches 42 resolved tickets with the same Okta lockout event and a recent password expiry.",
    articles: ["KB-112", "KB-120"],
    steps: [
      "Verify requester identity",
      "Unlock Okta account",
      "Send password reset link",
      "Confirm successful sign-in",
    ],
  },
  VPN: {
    diagnosis:
      "GlobalProtect is likely blocked by an unapproved system extension or an expired device certificate after the macOS 15.4 update.",
    nextSteps: [
      "Ask requester to allow the Palo Alto system extension",
      "Push certificate refresh from Jamf",
      "Confirm gateway reachability",
    ],
    confidence: 71,
    explanation:
      "Symptom matches KB-087, but the device OS version has not been confirmed by the requester.",
    articles: ["KB-087", "KB-090"],
    steps: [
      "Confirm OS and client version",
      "Approve system extension",
      "Refresh device certificate",
      "Verify VPN connection",
    ],
  },
  Network: {
    diagnosis:
      "Device receives a self-assigned address on HALDEN-CORP, which points to a DHCP or 802.1X certificate failure rather than an ISP outage.",
    nextSteps: [
      "Check whether others on the same floor are affected",
      "Renew network certificate",
      "Escalate to Infrastructure if multiple users report",
    ],
    confidence: 54,
    explanation:
      "Only one knowledge source matched and no device logs are attached. Correlated reports from the 4th floor suggest a possible access point fault.",
    articles: ["KB-064"],
    steps: [
      "Collect IP and SSID details",
      "Renew network certificate",
      "Check access point health",
      "Confirm connectivity restored",
    ],
  },
  Software: {
    diagnosis:
      "Requested application is available in the Self Service catalog; licensed titles require cost-center approval before deployment.",
    nextSteps: [
      "Point requester to the catalog entry",
      "Request manager approval if licensed",
      "Deploy via Intune once approved",
    ],
    confidence: 82,
    explanation: "Application name matches a catalog entry and two recent similar requests.",
    articles: ["KB-071", "KB-075"],
    steps: [
      "Confirm catalog availability",
      "Obtain license approval",
      "Deploy application",
      "Confirm installation",
    ],
  },
  Hardware: {
    diagnosis:
      "Likely a power delivery fault in the charger or dock; laptop battery health reported normal at last check-in 6 days ago.",
    nextSteps: [
      "Test with a known-good 65W charger",
      "Perform a power reset",
      "Arrange a swap if unresolved",
    ],
    confidence: 66,
    explanation:
      "Common pattern for this model, but no physical inspection yet. Last device check-in was 6 days ago.",
    articles: ["KB-033", "KB-041"],
    steps: [
      "Basic power triage",
      "Test known-good charger",
      "Book hardware swap",
      "Confirm device working",
    ],
  },
  System: {
    diagnosis:
      "Outlook token cache is stale after a recent password change, causing repeated credential prompts and a disconnected state.",
    nextSteps: [
      "Clear MicrosoftOffice16 entries in Credential Manager",
      "Restart Outlook and sign in",
      "Rebuild the Outlook profile if needed",
    ],
    confidence: 79,
    explanation: "Password was changed 2 days ago and the symptom matches KB-120 exactly.",
    articles: ["KB-120", "KB-125"],
    steps: [
      "Clear cached credentials",
      "Restart affected app",
      "Rebuild profile if needed",
      "Confirm with requester",
    ],
  },
};

interface Seed {
  n: number;
  subject: string;
  description: string;
  req: [string, string, string, string];
  device: string;
  category: Category;
  priority: Priority;
  status: Status;
  assignee: string | null;
  createdH: number;
  slaH: number; // hours from now (negative = overdue)
  confidence?: number;
  jira?: Ticket["jira"];
}

const SEEDS: Seed[] = [
  {
    n: 1048,
    subject: "VPN disconnects every few minutes since macOS update",
    description:
      "Since updating my MacBook last night, GlobalProtect connects for a minute and then shows “Gateway not responding”. I have a client call at 11:00 and need access to the shared drive and the CRM.",
    req: ["Elena Vasquez", "Sales", "Account Director", "Madrid"],
    device: 'MacBook Pro 14" · macOS 15.4 · HC-MBP-2231',
    category: "VPN",
    priority: "high",
    status: "open",
    assignee: "shreyas",
    createdH: 1.5,
    slaH: 2.2,
    jira: { key: "ITSD-3381", state: "Synced" },
  },
  {
    n: 1047,
    subject: "Whole 4th floor has Wi‑Fi but no internet",
    description:
      "Several of us on the 4th floor in Rotterdam are connected to HALDEN-CORP but nothing loads. Ethernet at the hot desks works.",
    req: ["Joost de Vries", "Finance", "Controller", "Rotterdam"],
    device: "Multiple devices · HALDEN-CORP SSID",
    category: "Network",
    priority: "critical",
    status: "escalated",
    assignee: "priya",
    createdH: 2.1,
    slaH: -0.4,
    jira: { key: "ITSD-3379", state: "Synced" },
  },
  {
    n: 1046,
    subject: "Locked out of Okta after password expired",
    description:
      "My password expired over the weekend and now Okta says my account is locked. I can't get into email or Slack.",
    req: ["Hannah Brooks", "Marketing", "Content Lead", "London"],
    device: "ThinkPad X1 Carbon · Windows 11",
    category: "Account & Password",
    priority: "high",
    status: "new",
    assignee: null,
    createdH: 0.6,
    slaH: 0.9,
  },
  {
    n: 1045,
    subject: "Need Tableau Desktop installed for quarterly reporting",
    description:
      "I need Tableau Desktop to build the Q4 board reporting pack. My manager has approved the license.",
    req: ["Ravi Menon", "Finance", "FP&A Analyst", "London"],
    device: "Dell Latitude 7440 · Windows 11",
    category: "Software",
    priority: "medium",
    status: "waiting",
    assignee: "daniel",
    createdH: 20,
    slaH: 14,
  },
  {
    n: 1044,
    subject: "Laptop won't turn on after travel",
    description:
      "My laptop was fine yesterday but won't power on at all this morning. No lights when charging.",
    req: ["Sofia Rossi", "Legal", "Counsel", "Milan"],
    device: 'MacBook Air 13" · HC-MBA-1876',
    category: "Hardware",
    priority: "high",
    status: "open",
    assignee: "tomas",
    createdH: 3.4,
    slaH: 1.1,
  },
  {
    n: 1043,
    subject: "Outlook keeps asking for my password",
    description:
      "Outlook says Disconnected and keeps popping up the sign-in window even though I enter the right password.",
    req: ["Marcus Feld", "Operations", "Logistics Manager", "Hamburg"],
    device: "HP EliteBook 840 · Windows 11",
    category: "System",
    priority: "medium",
    status: "open",
    assignee: "shreyas",
    createdH: 5,
    slaH: 3,
  },
  {
    n: 1042,
    subject: "New contractor needs VPN access from Monday",
    description:
      "We have a contractor, Lukas Brandt, starting Monday who needs VPN access to the engineering environment.",
    req: ["Chloe Martin", "Engineering", "Engineering Manager", "Paris"],
    device: "Contractor device · Windows 11",
    category: "VPN",
    priority: "low",
    status: "waiting",
    assignee: "ines",
    createdH: 26,
    slaH: 30,
  },
  {
    n: 1041,
    subject: "Second monitor not detected on dock",
    description: "Only one of my two monitors works through the Dell dock since this morning.",
    req: ["Aisha Khan", "Product", "Product Designer", "London"],
    device: "Dell Latitude 9440 · WD19 dock",
    category: "Hardware",
    priority: "low",
    status: "new",
    assignee: null,
    createdH: 1.2,
    slaH: 22,
  },
  {
    n: 1040,
    subject: "Adobe Creative Cloud says trial expired",
    description:
      "Illustrator is telling me my trial expired, but I've had a license for years. I have print deadlines this week.",
    req: ["Noah Petersen", "Marketing", "Senior Designer", "Copenhagen"],
    device: 'iMac 24" · macOS 15.3',
    category: "Software",
    priority: "medium",
    status: "open",
    assignee: "daniel",
    createdH: 7,
    slaH: 5,
    confidence: 58,
  },
  {
    n: 1039,
    subject: "Laptop extremely slow after Windows update",
    description:
      "Since Patch Tuesday everything takes ages to open and the fan is constantly running.",
    req: ["Greta Lindahl", "HR", "HR Business Partner", "Stockholm"],
    device: "Lenovo T14 · Windows 11 23H2",
    category: "System",
    priority: "medium",
    status: "new",
    assignee: null,
    createdH: 2.8,
    slaH: 5.5,
    confidence: 47,
  },
  {
    n: 1038,
    subject: "Can't connect to Wi‑Fi in Milan meeting rooms",
    description: "In meeting rooms 2A and 2B the Wi‑Fi drops constantly. Other areas seem fine.",
    req: ["Luca Bianchi", "Sales", "Regional Manager", "Milan"],
    device: 'MacBook Pro 16" · macOS 15.4',
    category: "Network",
    priority: "medium",
    status: "escalated",
    assignee: "priya",
    createdH: 30,
    slaH: -2,
    jira: { key: "ITSD-3361", state: "Pending" },
  },
  {
    n: 1037,
    subject: "MFA reset — lost phone",
    description:
      "I lost my phone yesterday and can't approve Okta Verify pushes. Need to set up MFA on my new phone.",
    req: ["Oliver Grant", "Engineering", "Backend Engineer", "London"],
    device: "iPhone 16 (new) · ThinkPad P1",
    category: "Account & Password",
    priority: "high",
    status: "open",
    assignee: "ines",
    createdH: 4,
    slaH: 0.5,
  },
  {
    n: 1036,
    subject: "Request: Visio for process mapping",
    description: "Please install Microsoft Visio. Needed for supplier onboarding process maps.",
    req: ["Marcus Feld", "Operations", "Logistics Manager", "Hamburg"],
    device: "HP EliteBook 840 · Windows 11",
    category: "Software",
    priority: "low",
    status: "resolved",
    assignee: "daniel",
    createdH: 28,
    slaH: 20,
  },
  {
    n: 1035,
    subject: "Password reset for shared finance mailbox",
    description:
      "We need the password reset for the AP shared mailbox that our scanning device uses.",
    req: ["Joost de Vries", "Finance", "Controller", "Rotterdam"],
    device: "Ricoh MFP · AP mailbox",
    category: "Account & Password",
    priority: "medium",
    status: "resolved",
    assignee: "ines",
    createdH: 6,
    slaH: 10,
  },
  {
    n: 1034,
    subject: "Keyboard keys sticking on laptop",
    description: "Several keys on my laptop keyboard stick or double-type.",
    req: ["Hannah Brooks", "Marketing", "Content Lead", "London"],
    device: "ThinkPad X1 Carbon · Windows 11",
    category: "Hardware",
    priority: "low",
    status: "resolved",
    assignee: "tomas",
    createdH: 8,
    slaH: 40,
  },
  {
    n: 1033,
    subject: "VPN slow when connecting from Singapore",
    description:
      "Traveling in Singapore this week; the VPN is connected but extremely slow for file shares.",
    req: ["Daniel Weiss", "Executive", "Chief Financial Officer", "Travelling"],
    device: 'MacBook Pro 14" · macOS 15.4',
    category: "VPN",
    priority: "high",
    status: "waiting",
    assignee: "priya",
    createdH: 18,
    slaH: 6,
  },
  {
    n: 1032,
    subject: "Teams crashes when sharing screen",
    description: "Teams closes immediately when I try to share my screen in meetings.",
    req: ["Aisha Khan", "Product", "Product Designer", "London"],
    device: 'MacBook Pro 14" · macOS 15.4',
    category: "Software",
    priority: "medium",
    status: "resolved",
    assignee: "shreyas",
    createdH: 4.5,
    slaH: 8,
  },
  {
    n: 1031,
    subject: "Printer on 2nd floor shows offline",
    description: "The printer near the kitchen on the 2nd floor shows offline for everyone.",
    req: ["Greta Lindahl", "HR", "HR Business Partner", "Stockholm"],
    device: "Canon iR-ADV · STO-2F-PRN01",
    category: "Network",
    priority: "low",
    status: "open",
    assignee: null,
    createdH: 22,
    slaH: 2,
  },
  {
    n: 1030,
    subject: "Blue screen on startup — CRITICAL_PROCESS_DIED",
    description:
      "My laptop blue screens shortly after login with CRITICAL_PROCESS_DIED. Happened 3 times.",
    req: ["Ravi Menon", "Finance", "FP&A Analyst", "London"],
    device: "Dell Latitude 7440 · Windows 11",
    category: "System",
    priority: "critical",
    status: "open",
    assignee: "tomas",
    createdH: 3,
    slaH: -0.2,
    confidence: 42,
  },
  {
    n: 1029,
    subject: "Need access to Jira Service Management",
    description:
      "I've joined the support rotation and need agent access to Jira Service Management.",
    req: ["Chloe Martin", "Engineering", "Engineering Manager", "Paris"],
    device: "—",
    category: "Account & Password",
    priority: "low",
    status: "resolved",
    assignee: "ines",
    createdH: 7.5,
    slaH: 30,
  },
];

function draftFor(s: Seed, steps: string[]) {
  const first = s.req[0].split(" ")[0];
  return `Hi ${first},\n\nThanks for the details. Based on what you've described, here's what I'd like you to try:\n\n${steps.map((x, i) => `${i + 1}. ${x}`).join("\n")}\n\nIf this doesn't resolve it, reply here and I'll arrange a remote session.\n\nBest,\nShreyas M Shenoy`;
}

function build(s: Seed): Ticket {
  const t = AI_TEMPLATES[s.category];
  const created = h(s.createdH);
  const confidence = s.confidence ?? t.confidence;
  const resolved = s.status === "resolved";
  const assigneeName = agentById(s.assignee)?.name;
  const messages: Message[] = [
    { id: "m1", kind: "requester", author: s.req[0], body: s.description, at: created },
  ];
  const activity: Activity[] = [
    {
      id: "a1",
      kind: "integration",
      text: "Ticket created from email intake",
      actor: "Email integration",
      at: created,
    },
    {
      id: "a2",
      kind: "classification",
      text: `Classified as ${s.category} · ${PRIORITY_LABEL[s.priority]} (confidence ${confidence}%) — accepted by agent`,
      actor: "SupportPilot AI",
      at: h(s.createdH - 0.02),
    },
  ];
  if (assigneeName) {
    activity.push({
      id: "a3",
      kind: "assignment",
      text: `Assigned to ${assigneeName}`,
      actor: "Routing rules",
      at: h(s.createdH - 0.05),
    });
    if (s.status !== "new") {
      messages.push({
        id: "m2",
        kind: "agent",
        author: assigneeName,
        body: `Hi ${s.req[0].split(" ")[0]}, thanks for reporting this — I'm looking into it now and will update you shortly.`,
        at: h(s.createdH - 0.25),
      });
    }
  }
  if (s.status === "open" || s.status === "escalated") {
    messages.push({
      id: "m3",
      kind: "note",
      author: assigneeName ?? "Daniel Okafor",
      body: `Checked device record: ${s.device}. ${t.nextSteps[0]}.`,
      at: h(Math.max(s.createdH - 0.4, 0.1)),
    });
  }
  if (s.status === "waiting") {
    messages.push({
      id: "m4",
      kind: "agent",
      author: assigneeName ?? "Support",
      body: "Could you confirm the exact error message and when it started? A screenshot would help.",
      at: h(Math.max(s.createdH - 1, 0.2)),
    });
    activity.push({
      id: "a4",
      kind: "status",
      text: "Status changed to Waiting on requester",
      actor: assigneeName ?? "Agent",
      at: h(Math.max(s.createdH - 1, 0.2)),
    });
  }
  if (s.status === "escalated") {
    messages.push({
      id: "m5",
      kind: "system",
      author: "System",
      body: "Escalated to Infrastructure. Jira issue linked.",
      at: h(Math.max(s.createdH - 0.6, 0.1)),
    });
    activity.push({
      id: "a5",
      kind: "status",
      text: "Escalated to Infrastructure",
      actor: assigneeName ?? "Agent",
      at: h(Math.max(s.createdH - 0.6, 0.1)),
    });
  }
  if (s.jira)
    activity.push({
      id: "a6",
      kind: "integration",
      text: `Linked Jira issue ${s.jira.key}`,
      actor: "Jira integration",
      at: h(Math.max(s.createdH - 0.65, 0.1)),
    });
  if (resolved) {
    messages.push({
      id: "m6",
      kind: "agent",
      author: assigneeName ?? "Support",
      body: "This should now be sorted. I'll close the ticket — reply if anything comes back.",
      at: h(Math.max(s.createdH - 2, 0.3)),
    });
    activity.push({
      id: "a7",
      kind: "status",
      text: "Status changed to Resolved",
      actor: assigneeName ?? "Agent",
      at: h(Math.max(s.createdH - 2, 0.3)),
    });
  }
  const doneCount = resolved ? 4 : s.status === "new" ? 0 : s.status === "waiting" ? 1 : 2;
  return {
    id: `SP-${s.n}`,
    subject: s.subject,
    description: s.description,
    requester: {
      name: s.req[0],
      email:
        s.req[0]
          .toLowerCase()
          .replace(/[^a-z ]/g, "")
          .replace(" ", ".") + "@halden.co",
      dept: s.req[1],
      title: s.req[2],
      location: s.req[3],
    },
    device: s.device,
    impact:
      s.priority === "critical"
        ? "Multiple people blocked"
        : s.priority === "high"
          ? "Can't do my job"
          : "Some work affected",
    attachments:
      s.n % 3 === 0
        ? [{ name: "screenshot-error.png", size: "284 KB" }]
        : s.n === 1048
          ? [
            { name: "globalprotect-log.txt", size: "41 KB" },
            { name: "vpn-error.png", size: "198 KB" },
          ]
          : [],
    category: s.category,
    priority: s.priority,
    status: s.status,
    assignee: s.assignee,
    team: agentById(s.assignee)?.team ?? "Service Desk L1",
    created,
    slaDue: new Date(DEMO_NOW.getTime() + s.slaH * 3600_000).toISOString(),
    firstResponseMin: s.status === "new" ? null : 8 + (s.n % 7) * 6,
    resolvedAt: resolved ? h(Math.max(s.createdH - 2, 0.3)) : null,
    ai: {
      ...t,
      confidence,
      explanation:
        s.confidence && s.confidence < 60
          ? `Low match against resolved tickets and limited device data. ${t.explanation}`
          : t.explanation,
      articles: s.n === 1039 ? [] : t.articles,
      draft: draftFor(s, t.nextSteps),
    },
    steps: t.steps.map((label, i) => ({ label, done: i < doneCount })),
    jira: s.jira ?? null,
    messages,
    activity,
    resolution: resolved ? "Resolved following the recommended runbook; requester confirmed." : "",
  };
}

export const SEED_TICKETS: Ticket[] = SEEDS.map(build);

// 30-day historical volume (sample data), ending today.
export const VOLUME_30D = [
  [38, 35],
  [42, 40],
  [31, 33],
  [22, 24],
  [18, 19],
  [45, 39],
  [41, 44],
  [39, 37],
  [36, 38],
  [44, 41],
  [20, 22],
  [16, 17],
  [48, 42],
  [43, 45],
  [40, 39],
  [37, 40],
  [35, 34],
  [21, 23],
  [17, 18],
  [46, 41],
  [44, 43],
  [39, 41],
  [42, 38],
  [36, 37],
  [19, 21],
  [15, 16],
  [49, 44],
  [45, 46],
  [41, 40],
  [20, 6],
].map(([created, resolved], i) => {
  const d = new Date(DEMO_NOW.getTime() - (29 - i) * 86400_000);
  return {
    date: d.toLocaleDateString("en-GB", { day: "numeric", month: "short" }),
    created,
    resolved,
  };
});
