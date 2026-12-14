# RSR TECH ERP — UI/UX Guidelines & Design System

**Document Owner:** Agent 06 (UI/UX Designer) & Agent 07 (Frontend Lead)  
**Stack:** React + TypeScript + Tailwind CSS  
**Version:** 1.0.0-foundation  

---

## 1. Original Brand & Visual Identity

RSR TECH ERP uses a **premium, crisp white-background international enterprise visual identity** paired with **curated, energetic colour gradients** and **bold, highly legible typography**. It must never look like a dull grey legacy ERP or generic boilerplate admin template.

### Colour Palette (Light Theme Primary + Dark Theme Parity)
| Token | Light Theme | Dark Theme | Usage |
|---|---|---|---|
| `--bg-canvas` | `#FFFFFF` (Pure White) | `#0B1120` | Primary workspace canvas & cards |
| `--bg-surface-subtle` | `#F8FAFC` (Slate 50) | `#111827` | Sidebar, table headers, subtle sections |
| `--border-default` | `#E2E8F0` | `#1E293B` | Crisp 1px card & input borders |
| `--text-primary` | `#0F172A` (Bold Ink) | `#F8FAFC` | Headings, KPI values, primary data |
| `--text-secondary` | `#475569` | `#94A3B8` | Field labels, secondary metadata |
| `--accent-primary` | `#2563EB` -> `#4F46E5` | `#3B82F6` -> `#6366F1` | Primary brand gradient (Royal Blue to Indigo) |
| `--grad-emerald` | `#059669` -> `#10B981` | Same | Revenue, Paid, Approved, Healthy KPIs |
| `--grad-amber` | `#D97706` -> `#F59E0B` | Same | Pending Approvals, Low Stock, Warnings |
| `--grad-rose` | `#E11D48` -> `#F43F5E` | Same | Overdue, Critical Defects, Blocked Orders |
| `--grad-violet` | `#7C3AED` -> `#A855F7` | Same | Manufacturing, Projects, Analytics accents |

### Typography
- **Font Family:** `Plus Jakarta Sans` (Display / Headings / KPIs) + `Inter` (Body / Tables / Forms) + `JetBrains Mono` (Codes, SKUs, Account Numbers, Monetary Columns).
- **Scale & Readability:**
  - Page Titles: `26px–30px`, `font-weight: 700` (Bold), tight tracking (`-0.02em`).
  - KPI Metric Values: `28px–34px`, `font-weight: 800` (ExtraBold), `tabular-nums`.
  - Section Headings: `18px–20px`, `font-weight: 700`.
  - Body & Table Text: `14px–15px` (never tiny 11px unreadable enterprise tables), `line-height: 1.5`.
  - Monetary & Numeric Columns: Right-aligned with `font-variant-numeric: tabular-nums`.

---

## 2. Application Shell & Navigation Architecture

### Collapsible Left Sidebar
- **Width:** `268px` expanded / `76px` collapsed (icon + tooltip mode).
- **Structure:** Grouped by Enterprise Domain with smooth collapsible submenus:
  1. **Executive Dashboard** (Global KPIs & Analytics)
  2. **CRM** (Leads, Customers, Opportunities, Campaigns, Support Tickets)
  3. **Sales** (Quotations, Sales Orders, Deliveries, Invoices, Payments, Returns)
  4. **Inventory & Warehouse** (Dashboard, Products, Warehouses, Stock Ledger, Transfers, MRP & Shortages)
  5. **Procurement** (Dashboard, Suppliers, Purchase Requests, RFQs, Purchase Orders, GRNs, Vendor Bills)
  6. **Manufacturing** (Dashboard & Action Center, Work Centres, BOMs, Production Orders, Quality, Maintenance)
  7. **Finance & Accounting** (Dashboard, Chart of Accounts, Journals, AR, AP, Banking, Fixed Assets, Budgets, Reports)
  8. **HR & Payroll** (Dashboard, Employees, Attendance, Leave, Shifts, Payroll, Recruitment, Performance)
  9. **Projects** (Executive Dashboard, Projects, Tasks, Timesheets, Expenses, Defects)
  10. **Organisation & Admin** (Companies, Branches, Users, Roles & RBAC, Approvals, Audit Logs, Integrations)
- **Platform Console (`/platform/*`):** Completely separate navigation shell with distinct indigo-slate header badge (`PLATFORM CONSOLE`) so platform admins never confuse it with a tenant workspace.

### Top Navigation Bar (`64px` height, sticky white with subtle bottom border)
1. **Left:** Sidebar toggle + Breadcrumb trail (`Finance / Journals / JV-2026-0142`).
2. **Center:** Global Command Search (`Ctrl+K` / `Cmd+K`) searching across pages, invoices, orders, customers, products, and employees.
3. **Right:**
   - **Company Switcher Dropdown** (displays active legal entity + currency badge; switches `X-Company-Id` and refreshes scoped queries).
   - **Quick Actions (`+`)** (New Invoice, New PO, New Lead, New Journal, Clock In).
   - **Notifications Bell** (Approvals, Low Stock, Production Exceptions, SLA alerts).
   - **Theme Toggle** (Light / Dark) + **User Profile Menu** (Profile, MFA, Sessions, Logout).

---

## 3. Dashboard & Module Layout Standards

- **KPI Card System:** White elevated card (`rounded-2xl`, subtle border, soft shadow) with a top or left gradient accent strip, bold icon badge, large `tabular-nums` metric, real period-over-period delta badge, and click-through drill-down to the filtered source list.
- **Global Filter Bar:** Sticky filter ribbon at the top of Executive & Module Dashboards: `Company` | `Branch` | `Department` | `Business Unit` | `Fiscal Year` | `Date Range` | `Export (PDF / Excel / CSV)`.
- **Data Tables:** Sticky header, server-side pagination, multi-column sorting, global search, facet status pills, column visibility toggle, row action menu, bulk selection bar, and horizontal scroll on tablet/mobile.
- **Forms:** Grouped into logical cards/sections with clear bold labels, required indicators (`*`), inline Zod validation messages, searchable async comboboxes, currency-formatted inputs, status ribbon (`DRAFT -> PENDING APPROVAL -> POSTED`), and sticky Save/Submit/Cancel footer bar.

---

## 4. Accessibility & Responsiveness

- **Breakpoints:** Mobile (`360px+` drawer sidebar), Tablet (`768px+`), Laptop (`1280px+`), Wide Desktop (`1536px+`).
- **Accessibility:** WCAG 2.1 AA colour contrast, full keyboard navigation (`Tab`, `Esc`, `Ctrl+K`), ARIA landmarks, focus-visible rings, and reduced-motion support.
