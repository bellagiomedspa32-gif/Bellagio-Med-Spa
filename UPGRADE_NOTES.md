# Patient-Friendly Upgrade Notes (Final)

## What was fixed from the prior version

- Replaced the lightweight prototype with a **full, production-style page** that includes complete program cards, complete modal content, and payment section.
- Restored the **full Classic All Services list** while keeping the required rule: **pick exactly 2**.
- Restored **Laser** and **PRP/PRF** as tabbed flows with dedicated pick logic per tab.

## Patient communication improvements

- Every modal now starts with a plain-language block: “How to explain to patients”.
- Added short, reusable step instructions staff can read out loud during consultations.
- Added visual pick slots (“Empty” → selected treatment name) so patients can see progress immediately.
- Added dynamic status lines (e.g., “select 1 more”, “complete”) to reduce confusion.

## Technical structure

JavaScript is organized into three focused pieces:

1. `ProgramModalManager` – open/close modals, escape handling, and payment scroll behavior.
2. `PickGroup` – selection limits, disabled states, slot rendering, and status messaging.
3. `initTabs` – tab activation + keyboard navigation for Laser and PRP/PRF.

## Preserved business rules

- Classic Program: **single All Services flow**, **Pick 2**.
- Laser Program: **Pick 1 service + Pick 1 area size**.
- PRP / PRF Program: **included treatment + Pick 1 target area**.
