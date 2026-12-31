# Super Admin Dashboard Foundation Plan

Phase 1 adds a Next.js Super Admin portal at `/super-admin-dashboard/`, following the lab-dashboard route, shell, sidebar, and thin-page pattern.

## Routes

- `/super-admin-dashboard/` Overview
- Placeholder module pages for the locked sidebar items

## Login

SuperUser and SuperAdmin OTP success stores JWT and redirects to `/super-admin-dashboard/`. Doctor, helpdesk, and labadmin redirects stay unchanged.

## Access

The shell loads `GET /api/superadmin/me/`. Sidebar items hide without the related view permission. Direct URLs show **Not authorized** when the permission is missing, and **Module not connected yet** when the administrator is allowed but the module is unfinished.

## Overview

The Overview page renders KPI cards, pending queues, lifecycle steps, and revenue figures from `GET /api/superadmin/overview/`. Unconnected values display as em dashes.
