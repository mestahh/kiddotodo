# KiddoTodo — Project Tickets

## Stack Reference

| Item | Version / Choice |
|---|---|
| Language | TypeScript (strict) |
| Framework | React Native 0.83 (pinned via Expo SDK 55 peer dep — do not override) |
| Expo | SDK 55, bare workflow |
| Build | EAS Build + EAS Submit |
| Targets | iOS only (iPhone + iPad) |
| Sync | CloudKit (private + shared database) |
| Local cache | react-native-mmkv |
| Monetization | RevenueCat |
| Testing | Jest (jest-expo preset) + @testing-library/react-native |
| Styling | React Native StyleSheet |

> **SDK note:** Expo SDK 55 resolves to RN 0.83 based on Expo's release cadence. After `npx create-expo-app`, confirm the pinned RN version in `node_modules/react-native/package.json`. Never manually override the RN version in `package.json` — let Expo's peer dependency resolution handle it.

---

## EPIC-01: Foundation & Project Setup

### KT-001: Initialise Expo bare workflow project
**Type:** Task | **Priority:** Critical | **Epic:** EPIC-01

**Description**
Bootstrap the project using `npx create-expo-app --template bare-minimum`. Apply TypeScript strict mode. Confirm the RN version matches Expo SDK 55's peer dep. Remove all Android references from `app.json`, `eas.json`, and native directories.

**Acceptance Criteria**
- [ ] `npx expo start` runs without errors on a physical iPhone
- [ ] `tsconfig.json` has `"strict": true`
- [ ] No `android/` directory exists in the repo
- [ ] `app.json` `platforms` is `["ios"]`
- [ ] `README.md` documents the one-time setup steps

**Technical Notes**
- Use `expo-modules-core` as the base for any future native modules.
- Commit the initial scaffold as a standalone commit before adding any packages.

---

### KT-002: Configure ESLint and Prettier
**Type:** Task | **Priority:** High | **Epic:** EPIC-01

**Description**
Set up ESLint with `@typescript-eslint` and `eslint-plugin-react-native`. Configure Prettier with a `.prettierrc`. Add lint and format scripts to `package.json`. Wire up a pre-commit hook via `husky` + `lint-staged`.

**Acceptance Criteria**
- [ ] `npm run lint` exits 0 on a clean repo
- [ ] `npm run format` reformats files in place
- [ ] Pre-commit hook blocks commits with lint errors
- [ ] TypeScript `no-explicit-any` rule is enabled

---

### KT-003: Configure Jest and Testing Library
**Type:** Task | **Priority:** High | **Epic:** EPIC-01

**Description**
Configure Jest using `jest-expo` preset. Install `@testing-library/react-native`. Add a `__tests__` directory convention. Confirm a trivial smoke test passes.

**Acceptance Criteria**
- [ ] `npm test` runs and a smoke test passes
- [ ] Coverage thresholds configured (statements 70%, branches 60%)
- [ ] `jest.config.ts` uses `jest-expo` preset
- [ ] Module name mapper handles `react-native-mmkv` mock

---

### KT-004: Configure EAS Build (iOS only)
**Type:** Task | **Priority:** High | **Epic:** EPIC-01

**Description**
Create `eas.json` with three profiles: `development` (simulator + device), `staging` (internal distribution), `production` (App Store). iOS only. Set the bundle identifier and Apple Team ID.

**Acceptance Criteria**
- [ ] `eas build --profile development --platform ios` succeeds
- [ ] `eas.json` has no Android profiles
- [ ] Bundle identifier set to `com.{team}.kiddotodo` (update with real team name)
- [ ] EAS project ID recorded in `app.json`

**Technical Notes**
- Use `EXPO_APPLE_TEAM_ID` environment variable for CI.

---

### KT-005: Install and configure react-native-mmkv
**Type:** Task | **Priority:** High | **Epic:** EPIC-01

**Description**
Install `react-native-mmkv`. Run `pod install`. Create a singleton `storage.ts` exporting a typed MMKV instance. Verify it survives app restart (data persists).

**Acceptance Criteria**
- [ ] `storage.set('test', 'hello')` persists across app restarts
- [ ] A typed wrapper `storage.ts` is exported from `src/storage/`
- [ ] Jest mock for mmkv is in `__mocks__/react-native-mmkv.ts`

---

## EPIC-02: CloudKit Integration

### KT-010: Enable CloudKit capability and configure container
**Type:** Task | **Priority:** Critical | **Epic:** EPIC-02

**Description**
In Xcode, enable iCloud capability and tick CloudKit. Create a CloudKit container named `iCloud.com.{team}.kiddotodo`. Add the container to the app's entitlements. Verify the container appears in App Store Connect > Certificates, Identifiers & Profiles.

**Acceptance Criteria**
- [ ] Entitlements file contains the CloudKit container identifier
- [ ] Container is visible in CloudKit Dashboard (cloudkit.apple.com)
- [ ] No entitlement errors in Xcode build log
- [ ] `app.json` entitlements config documents the container ID

**Technical Notes**
- With Expo bare workflow, entitlements live in `ios/KiddoTodo/KiddoTodo.entitlements`.
- The `expo-build-properties` plugin can inject entitlements for EAS builds.

---

### KT-011: Integrate CloudKit native bridge
**Type:** Task | **Priority:** Critical | **Epic:** EPIC-02

**Description**
Install `react-native-cloud-store` (the most maintained CloudKit bridge for RN bare workflow at time of writing). If the package is incompatible with RN 0.83, write a minimal Swift native module exposing only the operations needed (save, fetch, subscribe, delete). Run `pod install` and confirm the bridge builds.

**Acceptance Criteria**
- [ ] The bridge compiles against RN 0.83 without warnings
- [ ] A JS-side `CloudKitService` class wraps all bridge calls
- [ ] A manual test confirms a record can be written and read back from the CloudKit dashboard

**Technical Notes**
- If writing a custom module: use the new Swift-first architecture (`@objc` bridging via `RCTBridgeModule`). Avoid the legacy Obj-C bridge.
- Keep the native surface minimal — only the operations listed in KT-013 need native implementations.

---

### KT-012: Define CloudKit record schema
**Type:** Task | **Priority:** Critical | **Epic:** EPIC-02

**Description**
Design and document the CloudKit record types. Create the record types manually in the CloudKit Dashboard (Development environment). All field names must match the TypeScript models defined in KT-020.

**Record Types:**

**`Todo`**
| Field | Type | Notes |
|---|---|---|
| `id` | String | UUID, used as record name |
| `title` | String | Display title |
| `timeOfDay` | Int(64) | 0=Morning, 1=Evening, 2=Anytime |
| `recurrence` | Int(64) | 0=OneTime, 1=Daily, 2=Weekly |
| `recurrenceDays` | List<Int(64)> | Days of week for Weekly (0=Sun…6=Sat) |
| `isCompleted` | Int(64) | Boolean as int (0/1) |
| `completedAt` | Date/Time | Nullable |
| `completedByParent` | Int(64) | Boolean as int |
| `xpValue` | Int(64) | Points awarded on completion |
| `sortOrder` | Int(64) | Manual sort within group |
| `createdAt` | Date/Time | |
| `modifiedAt` | Date/Time | |

**`FamilyMeta`**
| Field | Type | Notes |
|---|---|---|
| `familyName` | String | Display name |
| `childName` | String | Child's first name |
| `childAvatar` | Int(64) | Avatar index |
| `totalXP` | Int(64) | Cumulative XP |
| `currentStreak` | Int(64) | Days in a row all todos completed |
| `longestStreak` | Int(64) | |
| `lastCompletedDate` | String | ISO date, for streak calculation |

**Acceptance Criteria**
- [ ] Both record types exist in CloudKit Dashboard (Development)
- [ ] Field names exactly match the TypeScript interfaces in `src/models/`
- [ ] Schema is exported as a `cloudkit-schema.json` reference file committed to the repo

---

### KT-013: Implement CloudKitService CRUD layer
**Type:** Task | **Priority:** Critical | **Epic:** EPIC-02

**Description**
Implement `src/services/CloudKitService.ts` with the following operations. All methods must return `Promise` and throw typed errors.

Operations:
- `saveTodo(todo: Todo): Promise<void>`
- `fetchAllTodos(): Promise<Todo[]>`
- `deleteTodo(id: string): Promise<void>`
- `saveFamilyMeta(meta: FamilyMeta): Promise<void>`
- `fetchFamilyMeta(): Promise<FamilyMeta | null>`

**Acceptance Criteria**
- [ ] Each operation has a corresponding unit test (mocking the native bridge)
- [ ] `CloudKitError` enum covers: `notAuthenticated`, `networkUnavailable`, `recordNotFound`, `serverError`
- [ ] All operations use the **private CloudKit database** (not public)
- [ ] A `CloudKitService.mock.ts` exists for use in other tests

---

### KT-014: CloudKit real-time subscriptions for live sync
**Type:** Task | **Priority:** High | **Epic:** EPIC-02

**Description**
Register a CloudKit subscription so that when the parent's device modifies a `Todo` record, the child's device receives a silent push notification and re-fetches. Implement the notification handler in AppDelegate (Swift) and route it to the JS layer.

**Acceptance Criteria**
- [ ] Parent marks a todo complete → child's device reflects it within ~5 seconds (foreground)
- [ ] Subscription is registered on first launch and idempotent on subsequent launches
- [ ] Push notification permission is **not** requested from the user (silent push only)
- [ ] Handler gracefully no-ops if the app is backgrounded

**Technical Notes**
- CloudKit subscriptions require `CKQuerySubscription` or `CKDatabaseSubscription`.
- Silent push requires `aps-environment` entitlement and Background Modes → Remote notifications capability.

---

### KT-015: Offline queue and sync-on-reconnect
**Type:** Task | **Priority:** Medium | **Epic:** EPIC-02

**Description**
When a CloudKit write fails due to network unavailability, queue the operation in mmkv. On network restore (use `@react-native-community/netinfo`), drain the queue and retry in order.

**Acceptance Criteria**
- [ ] Offline write is stored in mmkv under key `cloudkit_queue`
- [ ] Queue is drained automatically when connectivity returns
- [ ] Queue is capped at 100 operations; oldest entries drop on overflow with a warning logged
- [ ] Unit tests cover queue drain ordering

---

### KT-016: Conflict resolution strategy
**Type:** Task | **Priority:** Medium | **Epic:** EPIC-02

**Description**
Define and implement a conflict resolution policy. Since the parent is the only actor who can mark todos complete, and the child cannot mutate data, the main conflict scenario is two parent devices (rare but possible). Use **last-write-wins on `modifiedAt`** as the resolution strategy, implemented in `CloudKitService` via CloudKit's native `CKRecord` system fields.

**Acceptance Criteria**
- [ ] Policy is documented in `docs/sync-architecture.md`
- [ ] `CloudKitService.saveTodo` passes the server record's `CKRecord` to CloudKit on conflict rather than blindly overwriting
- [ ] Unit test simulates a conflict and asserts the newer `modifiedAt` wins

---

## EPIC-03: Data Model & Local Persistence

### KT-020: Define TypeScript data models
**Type:** Task | **Priority:** Critical | **Epic:** EPIC-03

**Description**
Define all shared TypeScript interfaces and enums in `src/models/`. These are the canonical types used by both the local store and CloudKit service.

```typescript
// src/models/Todo.ts
export enum TimeOfDay { Morning = 0, Evening = 1, Anytime = 2 }
export enum Recurrence { OneTime = 0, Daily = 1, Weekly = 2 }

export interface Todo {
  id: string;
  title: string;
  timeOfDay: TimeOfDay;
  recurrence: Recurrence;
  recurrenceDays: number[]; // 0=Sun…6=Sat, only for Weekly
  isCompleted: boolean;
  completedAt: string | null; // ISO 8601
  completedByParent: boolean;
  xpValue: number;
  sortOrder: number;
  createdAt: string;
  modifiedAt: string;
}

// src/models/FamilyMeta.ts
export interface FamilyMeta {
  familyName: string;
  childName: string;
  childAvatar: number;
  totalXP: number;
  currentStreak: number;
  longestStreak: number;
  lastCompletedDate: string | null; // ISO date YYYY-MM-DD
}

// src/models/Role.ts
export enum DeviceRole { Parent = 'parent', Child = 'child' }
```

**Acceptance Criteria**
- [ ] All models are pure TypeScript (no runtime dependencies)
- [ ] All models exported from `src/models/index.ts`
- [ ] 100% of other source files import models from `src/models`, never re-define inline

---

### KT-021: Implement mmkv-backed local store
**Type:** Task | **Priority:** High | **Epic:** EPIC-03

**Description**
Create `src/store/localStore.ts` using react-native-mmkv. Implement typed getters/setters for todos, family meta, device role, and the CloudKit offline queue. Use JSON serialisation for complex objects.

**Acceptance Criteria**
- [ ] `localStore.getTodos()` returns `Todo[]`
- [ ] `localStore.setTodos(todos)` serialises to mmkv
- [ ] `localStore.getRole()` returns `DeviceRole | null`
- [ ] All accessors have unit tests using the mmkv mock

---

### KT-022: Sync bridge — mmkv as cache, CloudKit as source of truth
**Type:** Task | **Priority:** High | **Epic:** EPIC-03

**Description**
Implement `src/store/syncStore.ts` that coordinates between the local mmkv cache and CloudKit. On app foreground, fetch from CloudKit and update mmkv. On any mutation, write to CloudKit first, then update mmkv on success (or queue if offline).

**Acceptance Criteria**
- [ ] App foreground triggers a CloudKit fetch and local cache update
- [ ] Mutation path: CloudKit write → on success → mmkv update
- [ ] Failed CloudKit writes enqueue in the offline queue (KT-015)
- [ ] A React context `SyncContext` exposes todos and family meta to the component tree

---

### KT-023: Recurring todo daily reset
**Type:** Task | **Priority:** High | **Epic:** EPIC-03

**Description**
Implement logic that resets `isCompleted` and `completedAt` for recurring todos at midnight local time. This runs on app foreground by comparing the last known date (stored in mmkv) to today. If they differ, reset eligible todos and sync to CloudKit.

**Acceptance Criteria**
- [ ] Daily todos reset every calendar day at midnight (detected on next foreground)
- [ ] Weekly todos reset only on their specified `recurrenceDays`
- [ ] One-time completed todos are **not** reset
- [ ] Reset writes propagate to CloudKit via `syncStore`
- [ ] Unit tests cover: same-day (no reset), next-day (daily resets), weekly-day-match, weekly-day-no-match

---

## EPIC-04: Role & Family Setup

### KT-030: Onboarding flow — device role selection
**Type:** Story | **Priority:** Critical | **Epic:** EPIC-04

**Description**
On first launch (no role stored in mmkv), show an onboarding screen where the user picks **Parent** or **Child**. Parent setup asks for a family name and child's name. Child setup only requires selecting an avatar. The role is persisted in mmkv.

**Acceptance Criteria**
- [ ] Onboarding skipped on subsequent launches
- [ ] Parent flow collects: family name, child name, 4-digit PIN
- [ ] Child flow collects: avatar selection (min 6 options)
- [ ] Both flows trigger initial CloudKit fetch after completion
- [ ] "Already set up on another device? Restore" link visible on child screen

---

### KT-031: Parent PIN protection
**Type:** Story | **Priority:** Critical | **Epic:** EPIC-04

**Description**
The parent mode is protected by a 4-digit PIN set during onboarding. Whenever a parent-only action is triggered (complete todo, add/edit/delete todo, access settings), a PIN entry modal appears. Successful entry grants a 5-minute session token stored in memory (not mmkv).

**Acceptance Criteria**
- [ ] PIN entry modal is a fullscreen overlay with 4 digit pads
- [ ] 3 wrong attempts locks the app for 30 seconds
- [ ] Session token expires after 5 minutes of inactivity
- [ ] PIN is stored as a SHA-256 hash in mmkv (never plaintext)
- [ ] "Forgot PIN" path: deletes local role data and re-triggers onboarding

**Technical Notes**
- Do not use biometrics in v1; keep the scope simple.
- The PIN hash must use a device-specific salt stored separately in mmkv.

---

### KT-032: Role persistence and context
**Type:** Task | **Priority:** High | **Epic:** EPIC-04

**Description**
Create a `RoleContext` React context that exposes `role: DeviceRole`, `isParentUnlocked: boolean`, and `unlockParent(pin: string): boolean`. Wrap the app root with this provider. All permission checks in the UI consume this context.

**Acceptance Criteria**
- [ ] `useRole()` hook available throughout the app
- [ ] Parent-only components render nothing (not just disabled) when `isParentUnlocked` is false
- [ ] Session token invalidation triggers re-lock without remounting the component tree

---

### KT-033: Family pairing via CloudKit sharing
**Type:** Story | **Priority:** High | **Epic:** EPIC-04

**Description**
The parent device creates a CloudKit shared record zone and generates a sharing URL. The child taps "Join family" in onboarding and enters the URL (or scans a QR code). After joining, both devices read/write to the same shared zone.

**Acceptance Criteria**
- [ ] Parent onboarding screen has a "Share with child's device" button
- [ ] A QR code is displayed alongside the share URL
- [ ] Child onboarding has a "Scan / Paste share link" option
- [ ] After pairing, child device can read all todos from CloudKit
- [ ] Pairing survives app restart (zone ID stored in mmkv)

**Technical Notes**
- Use `CKShare` and `UICloudSharingController` on the native side.
- The shared zone must be in the **private database** with participant role set to read-only for the child's Apple ID.
- The child Apple ID does NOT need to be known by the parent — CloudKit sharing handles this.

---

## EPIC-05: Todo Core Features

### KT-040: Child home screen — todo list
**Type:** Story | **Priority:** Critical | **Epic:** EPIC-05

**Description**
The main screen children see. Todos are grouped by `TimeOfDay` (Morning → Evening → Anytime). Each group is a section with a header. Completed todos move to the bottom of their section with a strikethrough style. The screen shows the child's name, avatar, current XP, and streak at the top.

**Acceptance Criteria**
- [ ] Sections render in order: Morning, Evening, Anytime
- [ ] Empty sections are hidden
- [ ] Completed todos are visually distinct (muted, strikethrough) and sorted last within section
- [ ] FlatList (or SectionList) is used — not ScrollView with map
- [ ] Pull-to-refresh triggers a CloudKit fetch
- [ ] Screen is read-only for the child (no tappable actions that require parent)

---

### KT-041: Create todo (parent only)
**Type:** Story | **Priority:** Critical | **Epic:** EPIC-05

**Description**
Parent-only screen to create a new todo. Fields: title, time of day, recurrence type, recurrence days (if weekly), XP value (preset options: 5 / 10 / 20 / 50). PIN gate on entry.

**Acceptance Criteria**
- [ ] All fields validated before save
- [ ] Title max 60 characters with counter
- [ ] XP picker shows 4 preset values (5 / 10 / 20 / 50) as tappable chips
- [ ] On save: writes to CloudKit, updates local mmkv, navigates back
- [ ] New todo appears immediately in the list (optimistic UI)

---

### KT-042: Edit todo (parent only)
**Type:** Story | **Priority:** High | **Epic:** EPIC-05

**Description**
Long-press or swipe-to-reveal edit action on a todo card (parent mode active). Opens the same form as KT-041 pre-filled. Saving overwrites the CloudKit record.

**Acceptance Criteria**
- [ ] Edit form is pre-populated with existing values
- [ ] Changing recurrence from Daily to OneTime clears `recurrenceDays`
- [ ] `modifiedAt` updated on save
- [ ] Edit action is hidden in child mode

---

### KT-043: Delete todo (parent only)
**Type:** Story | **Priority:** High | **Epic:** EPIC-05

**Description**
Swipe-to-reveal delete action on a todo card (parent mode active). Confirmation dialog before deletion. Deletes from CloudKit and removes from local cache.

**Acceptance Criteria**
- [ ] Confirmation dialog text: "Delete '[title]'? This cannot be undone."
- [ ] Optimistic removal from list before CloudKit confirms
- [ ] If CloudKit delete fails, item reappears with a toast error
- [ ] Delete action hidden in child mode

---

### KT-044: Mark todo complete (parent only)
**Type:** Story | **Priority:** Critical | **Epic:** EPIC-05

**Description**
The primary parent action. A large checkmark button on each todo card is visible to both roles but only tappable by the parent (PIN gated). On completion: award XP, update streak, trigger completion animation (KT-054).

**Acceptance Criteria**
- [ ] Tapping the checkmark in child mode shows a friendly "Ask a parent to check this off!" tooltip
- [ ] Tapping in parent mode (session active) completes immediately; otherwise shows PIN modal
- [ ] `completedAt`, `completedByParent`, `isCompleted` all set on the record
- [ ] XP and streak updated in `FamilyMeta` and synced to CloudKit
- [ ] Completion animation plays on the child's device when sync arrives

---

### KT-045: One-time todo behaviour
**Type:** Task | **Priority:** High | **Epic:** EPIC-05

**Description**
A one-time todo, once completed, moves to a "Done" archive section at the bottom of the list. It does not reset. After 7 days it is automatically deleted from CloudKit and local cache.

**Acceptance Criteria**
- [ ] Completed one-time todos appear in a collapsible "Done" section
- [ ] "Done" section is collapsed by default
- [ ] Auto-delete runs on app foreground if `completedAt` > 7 days ago
- [ ] Auto-delete syncs to CloudKit

---

### KT-046: Recurring todo recurrence logic
**Type:** Task | **Priority:** High | **Epic:** EPIC-05

**Description**
Recurring todos reset according to KT-023. This ticket covers the business logic layer: `src/logic/recurrenceLogic.ts`. Pure functions, fully unit-tested.

Functions:
- `shouldResetToday(todo: Todo, today: string): boolean`
- `resetTodo(todo: Todo): Todo` — returns new object with `isCompleted: false`, `completedAt: null`
- `getNextResetDate(todo: Todo, from: string): string`

**Acceptance Criteria**
- [ ] 100% unit test coverage for all three functions
- [ ] Edge cases: end-of-month, leap year, day rollover at midnight

---

### KT-047: Todo time-of-day grouping and display
**Type:** Task | **Priority:** Medium | **Epic:** EPIC-05

**Description**
Section headers for Morning / Evening / Anytime use distinct icons and background colours. Morning: sun icon, warm yellow. Evening: moon icon, deep blue/purple. Anytime: sparkle icon, neutral.

**Acceptance Criteria**
- [ ] Section headers render correct icon and colour per group
- [ ] Icons sourced from `@expo/vector-icons` (no extra icon library)
- [ ] Section header height is consistent and touch-target safe (min 44pt)

---

### KT-048: Manual sort order within groups
**Type:** Story | **Priority:** Low | **Epic:** EPIC-05

**Description**
Parent can long-press and drag to reorder todos within a group. Uses `react-native-draggable-flatlist`. Sort order persisted via `sortOrder` field. Child sees the parent-defined order.

**Acceptance Criteria**
- [ ] Drag handle visible in parent mode only
- [ ] Reorder updates `sortOrder` on all affected todos in a batch CloudKit write
- [ ] Order is stable across app restarts

---

## EPIC-06: Gamification

### KT-050: XP / points system
**Type:** Story | **Priority:** High | **Epic:** EPIC-06

**Description**
Each todo carries an `xpValue` (5/10/20/50). On completion, the child earns that XP. Total XP is stored in `FamilyMeta.totalXP` and used for levelling. Implement `src/logic/xpLogic.ts`.

Functions:
- `addXP(meta: FamilyMeta, amount: number): FamilyMeta`
- `getLevel(totalXP: number): number` — Level thresholds: 0/50/150/300/500/800/1200/2000
- `getXPToNextLevel(totalXP: number): number`

**Acceptance Criteria**
- [ ] XP is never decremented (completed = earned, even if reset later)
- [ ] `getLevel` returns a level 1–8 (8 = max for v1)
- [ ] Unit tests cover all level thresholds and boundary values

---

### KT-051: Daily streak tracking
**Type:** Story | **Priority:** High | **Epic:** EPIC-06

**Description**
A streak increments when all recurring todos due today are completed before midnight. It resets to 0 if any are missed. Track using `FamilyMeta.currentStreak`, `longestStreak`, and `lastCompletedDate`. Logic in `src/logic/streakLogic.ts`.

Functions:
- `evaluateStreak(meta: FamilyMeta, todos: Todo[], today: string): FamilyMeta`

**Acceptance Criteria**
- [ ] Streak increments only when all due-today todos are completed
- [ ] Streak resets correctly on a missed day
- [ ] `longestStreak` is updated whenever `currentStreak` exceeds it
- [ ] Unit tests cover: streak continues, streak breaks, first day, all-complete

---

### KT-052: Level system and level-up screen
**Type:** Story | **Priority:** Medium | **Epic:** EPIC-06

**Description**
When `getLevel(totalXP)` increases after a completion, show a fullscreen level-up celebration modal (animation + level badge). The modal auto-dismisses after 3 seconds or on tap.

**Acceptance Criteria**
- [ ] Level-up modal plays a celebratory animation (Lottie or Reanimated)
- [ ] Modal shows new level number and level name (define 8 level names, e.g. "Star Helper", "Super Helper", etc.)
- [ ] Modal does not show if no level change
- [ ] Level names are defined in `src/constants/levels.ts`

---

### KT-053: Badges and achievements
**Type:** Story | **Priority:** Medium | **Epic:** EPIC-06

**Description**
Implement a badge system with at least 8 achievements for v1. Badges are stored as a string array of badge IDs in mmkv (not CloudKit — badges are local and cosmetic only). Display in child's profile section.

**V1 Badge List:**
| ID | Name | Trigger |
|---|---|---|
| `first_done` | First Step | Complete first todo |
| `streak_3` | Hat Trick | 3-day streak |
| `streak_7` | Week Warrior | 7-day streak |
| `level_3` | Rising Star | Reach level 3 |
| `level_5` | Super Helper | Reach level 5 |
| `morning_5` | Early Bird | Complete 5 morning todos |
| `evening_5` | Night Owl | Complete 5 evening todos |
| `all_done` | Perfect Day | Complete all todos in one day |

**Acceptance Criteria**
- [ ] Badges are evaluated after every completion event
- [ ] A newly earned badge shows a toast notification with badge icon
- [ ] Badge collection screen shows all badges (locked ones greyed out)
- [ ] Badge logic in `src/logic/badgeLogic.ts`, fully unit-tested

---

### KT-054: Completion animation
**Type:** Story | **Priority:** High | **Epic:** EPIC-06

**Description**
When a todo is marked complete (both on the parent's device immediately and on the child's device when sync arrives), play a short celebration animation on the todo card. Use Reanimated 2 for a confetti burst or star scatter effect. Keep it under 1 second.

**Acceptance Criteria**
- [ ] Animation plays in under 1 second
- [ ] Animation does not block UI interaction after 200ms
- [ ] Animation plays correctly on both parent and child device
- [ ] Reduce-motion accessibility setting skips the animation

---

### KT-055: Child progress dashboard
**Type:** Story | **Priority:** Medium | **Epic:** EPIC-06

**Description**
A tab or section in the child home screen showing: current level badge, XP progress bar to next level, current streak flame icon + count, and today's completion count (e.g. "3 of 5 done").

**Acceptance Criteria**
- [ ] XP bar animates when XP increases
- [ ] Streak count has a flame icon that grows brighter at higher streaks
- [ ] "Today's progress" updates live when todos are completed
- [ ] All values sourced from `SyncContext`, not fetched independently

---

### KT-056: Weekly summary for parent
**Type:** Story | **Priority:** Low | **Epic:** EPIC-06

**Description**
A parent-facing weekly stats screen showing: days each todo was completed, current streak, total XP earned this week, and any badges earned this week.

**Acceptance Criteria**
- [ ] Stats cover the last 7 calendar days
- [ ] Per-todo completion heatmap (7 columns, green = done, grey = missed)
- [ ] Parent must be in unlocked state to view
- [ ] Data is computed from local mmkv history (a completion log written on each completion event)

**Technical Notes**
- Requires adding a `completionLog: { date: string; todoId: string }[]` array to local mmkv. Max 90 entries (90-day history). Not synced to CloudKit.

---

## EPIC-07: UI/UX & Design System

### KT-060: Design tokens and theme
**Type:** Task | **Priority:** High | **Epic:** EPIC-07

**Description**
Define all design tokens in `src/theme/`. Colours, typography scale, spacing scale, border radii, shadow presets. Tokens must support a future dark mode (light theme only in v1 but token-structured for extension).

```
src/theme/
  colors.ts      – palette + semantic aliases
  typography.ts  – font sizes, weights, line heights
  spacing.ts     – 4pt grid scale (4, 8, 12, 16, 24, 32, 48, 64)
  radii.ts       – xs/sm/md/lg/xl/full
  shadows.ts     – sm/md/lg
  index.ts       – re-exports all
```

**Acceptance Criteria**
- [ ] No hardcoded colour values anywhere in `src/` outside `src/theme/`
- [ ] Colours are playful and child-friendly (warm, high-contrast, accessible)
- [ ] Typography uses a rounded, friendly typeface (use `expo-font` to load a custom font, e.g. Nunito or Fredoka One)
- [ ] All colour pairs used in the UI pass WCAG AA contrast ratio

---

### KT-061: Navigation structure
**Type:** Task | **Priority:** Critical | **Epic:** EPIC-07

**Description**
Configure React Navigation with a root stack containing:
- `OnboardingStack` (shown before role is set)
- `ChildTabNavigator` (shown when role = Child)
  - Home tab (todo list)
  - Progress tab (badges, stats)
- `ParentStack` (shown when role = Parent, unlocked)
  - Todo list with parent controls overlay
  - Add/Edit todo modal
  - Settings screen
  - Weekly summary

**Acceptance Criteria**
- [ ] Navigation types are fully typed (`@types/react-navigation` + typed route params)
- [ ] Deep link support not required for v1
- [ ] Navigators render the correct screens based on `RoleContext`
- [ ] Back navigation on the child screens is disabled (no accidental back swipe to onboarding)

---

### KT-062: Todo card component
**Type:** Task | **Priority:** Critical | **Epic:** EPIC-07

**Description**
The core UI component `<TodoCard>`. Has two variants: `child` (read-only, large checkmark button with tooltip) and `parent` (shows edit/delete swipe actions). Props: `todo`, `variant`, `onComplete`, `onEdit`, `onDelete`.

**Acceptance Criteria**
- [ ] Component is fully typed
- [ ] Child variant: checkmark is large (min 44pt), tapping shows friendly tooltip
- [ ] Parent variant: checkmark completes immediately (with PIN session), swipe left shows edit/delete
- [ ] Completed state: card has reduced opacity + strikethrough title
- [ ] Snapshot test covers both variants × completed/incomplete

---

### KT-063: Playful character / mascot
**Type:** Story | **Priority:** Medium | **Epic:** EPIC-07

**Description**
Source or create a simple mascot character (an animal or robot) that appears on the home screen, level-up modal, and empty states. Use static SVG assets for v1 (no lottie required for the mascot itself). The mascot reacts to streak levels with different expressions.

**Acceptance Criteria**
- [ ] Mascot has at least 3 expression variants: neutral, happy, celebrating
- [ ] Happy expression shown when streak > 0
- [ ] Celebrating expression shown on level-up and badge earn
- [ ] SVG assets committed to `src/assets/mascot/`
- [ ] Asset license is free for commercial use (document in `ATTRIBUTIONS.md`)

---

### KT-064: Empty states and loading states
**Type:** Task | **Priority:** Medium | **Epic:** EPIC-07

**Description**
Design and implement empty states for: no todos yet (parent view), all todos complete for the day (child view), no badges yet, and the loading skeleton while CloudKit fetches.

**Acceptance Criteria**
- [ ] Each empty state has an illustration, a heading, and a sub-text
- [ ] "All done!" empty state is celebratory (use mascot celebrating variant)
- [ ] Loading skeleton uses `@shopify/restyle` shimmer OR a simple animated opacity pulse
- [ ] No empty state shows a raw spinner alone

---

### KT-065: Micro-animations
**Type:** Task | **Priority:** Medium | **Epic:** EPIC-07

**Description**
Use Reanimated 2 for: list item entry animation (slide-up + fade on mount), checkmark press spring animation, streak counter increment animation, and XP bar fill animation.

**Acceptance Criteria**
- [ ] All animations use `useAnimatedStyle` / `withSpring` / `withTiming` — no `Animated` from RN core
- [ ] Animations respect `AccessibilityInfo.isReduceMotionEnabled()` — static fallback when true
- [ ] No animation runs longer than 400ms

---

### KT-066: App icon and splash screen
**Type:** Task | **Priority:** Medium | **Epic:** EPIC-07

**Description**
Create and configure the iOS app icon (1024×1024 source, Expo generates all sizes) and the splash screen using `expo-splash-screen`. The splash screen shows the mascot character on a solid background colour matching the app theme.

**Acceptance Criteria**
- [ ] App icon PNG at 1024×1024 committed to `assets/`
- [ ] No alpha channel in app icon (App Store requirement)
- [ ] Splash screen hides only after initial CloudKit fetch completes (or times out after 3s)
- [ ] Splash background colour matches `colors.background.primary`

---

## EPIC-08: RevenueCat & Monetization

### KT-070: Integrate RevenueCat SDK
**Type:** Task | **Priority:** High | **Epic:** EPIC-08

**Description**
Install `react-native-purchases` (RevenueCat SDK). Initialise with the RevenueCat API key on app startup (before any paywall check). Create `src/services/PurchaseService.ts` wrapping the SDK.

**Acceptance Criteria**
- [ ] SDK initialised in `App.tsx` before the navigation tree renders
- [ ] RevenueCat API key stored in `src/constants/config.ts` (not hardcoded inline)
- [ ] `PurchaseService.getEntitlement()` returns `'premium' | 'free'`
- [ ] `PurchaseService.purchase(packageType)` handles success, cancellation, and error
- [ ] `PurchaseService.restorePurchases()` implemented

---

### KT-071: Configure products in App Store Connect and RevenueCat
**Type:** Task | **Priority:** High | **Epic:** EPIC-08

**Description**
Create three in-app purchase products in App Store Connect and configure them in RevenueCat dashboard.

| Product ID | Type | Price |
|---|---|---|
| `kiddotodo_monthly` | Auto-renewable subscription | $2.99/month |
| `kiddotodo_annual` | Auto-renewable subscription | $19.99/year |
| `kiddotodo_lifetime` | Non-consumable | $29.99 |

Create one RevenueCat Offering named `default` containing one Package with all three as options. Create one Entitlement named `premium`.

**Acceptance Criteria**
- [ ] All three products visible in RevenueCat dashboard under `default` offering
- [ ] Sandbox purchases work in TestFlight
- [ ] `PurchaseService.getOffering()` returns all three packages

**Technical Notes**
- Lifetime (perpetual) must be a **non-consumable** IAP, not a subscription — App Store does not support a "lifetime subscription" product type.
- Annual price point of $19.99 vs $35.88 (12×$2.99) = 44% saving — display this saving in the paywall.

---

### KT-072: Paywall screen
**Type:** Story | **Priority:** High | **Epic:** EPIC-08

**Description**
A modal paywall screen shown when a user tries to use a feature beyond the free tier. Shows all three plans, highlights the annual plan (best value badge), and displays the saving percentage. A "Restore purchases" link is below the CTA buttons.

**Acceptance Criteria**
- [ ] Annual plan has a "Best Value — Save 44%" badge
- [ ] All three plans show the localised price from RevenueCat (not hardcoded)
- [ ] Loading state while prices fetch from StoreKit
- [ ] "Restore purchases" triggers `PurchaseService.restorePurchases()`
- [ ] Privacy Policy and Terms links in small text at bottom
- [ ] Paywall can be dismissed (user stays on free tier)

---

### KT-073: Free tier definition and feature gating
**Type:** Story | **Priority:** High | **Epic:** EPIC-08

**Description**
Define the free tier limits. Gate features using `PurchaseService.getEntitlement()`.

**Free tier:**
- Max 3 todos
- No recurring todos (one-time only)
- No badges
- Basic XP/streak still visible

**Premium:**
- Unlimited todos
- All recurrence types
- All badges and gamification

**Acceptance Criteria**
- [ ] Trying to create a 4th todo on free tier shows the paywall
- [ ] Trying to set recurrence on free tier shows the paywall
- [ ] Entitlement check is cached locally by RevenueCat SDK (works offline)
- [ ] A `useEntitlement()` hook exposes `isPremium: boolean` to all components

---

### KT-074: Restore purchases flow
**Type:** Story | **Priority:** Medium | **Epic:** EPIC-08

**Description**
"Restore Purchases" button in the app settings screen (and on the paywall). On tap, calls `Purchases.restoreProductsAndActivateEntitlements()`. Shows a success or failure toast.

**Acceptance Criteria**
- [ ] Restore button in Settings screen
- [ ] Success toast: "Your purchase has been restored!"
- [ ] Failure toast with support email link
- [ ] Entitlement status refreshed in `useEntitlement()` after restore

---

### KT-075: Subscription status in settings
**Type:** Story | **Priority:** Low | **Epic:** EPIC-08

**Description**
Settings screen (parent only) shows current subscription status: free / monthly (renews date) / annual (renews date) / lifetime. A "Manage subscription" link opens the iOS subscription management sheet.

**Acceptance Criteria**
- [ ] Status label is correct for each plan type
- [ ] Renewal date shown for active subscriptions
- [ ] "Manage subscription" uses `Linking.openURL('https://apps.apple.com/account/subscriptions')`
- [ ] Lifetime users see "Lifetime — no renewal" with a ✓ icon

---

## EPIC-09: Testing

### KT-080: Unit tests — data models and pure logic
**Type:** Task | **Priority:** High | **Epic:** EPIC-09

**Description**
Write unit tests for all pure logic modules: `xpLogic.ts`, `streakLogic.ts`, `badgeLogic.ts`, `recurrenceLogic.ts`. Aim for 100% branch coverage on these files.

**Acceptance Criteria**
- [ ] 100% branch coverage on all four logic files
- [ ] Tests run in under 2 seconds total
- [ ] No mocking required (pure functions)

---

### KT-081: Unit tests — sync and store
**Type:** Task | **Priority:** High | **Epic:** EPIC-09

**Description**
Test `syncStore.ts`, `localStore.ts`, and the offline queue using mmkv mock and CloudKit service mock.

**Acceptance Criteria**
- [ ] Offline queue enqueue/drain tested
- [ ] Conflict resolution tested (KT-016 scenarios)
- [ ] mmkv mock correctly simulates persistence within a test run

---

### KT-082: Component tests — core UI
**Type:** Task | **Priority:** Medium | **Epic:** EPIC-09

**Description**
Write `@testing-library/react-native` tests for: `<TodoCard>` (both variants), `<PINModal>`, `<PaywallScreen>`, and `<ProgressDashboard>`.

**Acceptance Criteria**
- [ ] `<TodoCard>` child variant: checkmark tap shows tooltip, does not call `onComplete`
- [ ] `<TodoCard>` parent variant: checkmark tap calls `onComplete`
- [ ] `<PINModal>` correct PIN calls `onSuccess`, 3 wrong calls lock
- [ ] `<PaywallScreen>` renders three package options from mocked RevenueCat

---

### KT-083: Integration test — CloudKit sync mock
**Type:** Task | **Priority:** Medium | **Epic:** EPIC-09

**Description**
Write an integration test that mocks the CloudKit native bridge and exercises the full flow: create todo → CloudKit save → simulate subscription notification → fetch → assert local state updated.

**Acceptance Criteria**
- [ ] Full round-trip tested with a bridge mock
- [ ] Offline queue integration tested (write offline → reconnect → drain)
- [ ] Test does not require a real CloudKit container

---

## EPIC-10: Release & DevOps

### KT-090: EAS Build profiles — all environments
**Type:** Task | **Priority:** High | **Epic:** EPIC-10

**Description**
Finalize `eas.json` with three profiles. Development: local simulator + device, debug JS. Staging: internal distribution (TestFlight), production JS bundle, staging RevenueCat key. Production: App Store submission, production RevenueCat key.

**Acceptance Criteria**
- [ ] `eas build --profile staging` produces a TestFlight-ready IPA
- [ ] `eas build --profile production` produces an App Store-ready IPA
- [ ] RevenueCat API keys differ between staging and production (env vars)
- [ ] CloudKit container environment is Development for staging, Production for production

---

### KT-091: TestFlight internal testing
**Type:** Task | **Priority:** High | **Epic:** EPIC-10

**Description**
Set up internal TestFlight group with at least 2 test devices (parent + child). Run a full end-to-end test: onboarding → pairing → create todo → child sees it → parent completes → XP awarded.

**Acceptance Criteria**
- [ ] Both devices enrolled in the internal TestFlight group
- [ ] Full E2E flow works on physical devices
- [ ] CloudKit sandbox confirms records are being written and read
- [ ] RevenueCat sandbox purchase completes successfully

---

### KT-092: EAS Submit — App Store
**Type:** Task | **Priority:** Medium | **Epic:** EPIC-10

**Description**
Configure `eas submit` for the production profile. Prepare App Store Connect metadata: app name, subtitle, description (highlight child-friendly, parent-controlled, no ads, family focus), keywords, age rating (4+), privacy policy URL.

**Acceptance Criteria**
- [ ] `eas submit --platform ios` uploads without errors
- [ ] App Store listing copy is written and reviewed
- [ ] Age rating is 4+ (no user-generated content, no web access within app)
- [ ] Privacy policy URL is live and covers CloudKit data usage and RevenueCat

---

### KT-093: App Store privacy and compliance checklist
**Type:** Task | **Priority:** High | **Epic:** EPIC-10

**Description**
Complete the App Store privacy nutrition label. KiddoTodo collects no data directly, but RevenueCat and CloudKit have their own data practices that must be declared. Confirm COPPA compliance given the child-user audience.

**Acceptance Criteria**
- [ ] Privacy nutrition label filled in App Store Connect (expected: purchase history via RevenueCat, iCloud data via CloudKit)
- [ ] No third-party analytics SDK in the app (Firebase Analytics, Mixpanel, etc. are prohibited in v1)
- [ ] RevenueCat is listed as a third-party data use in the privacy policy
- [ ] Legal review note: because the app is designed for children under 13, confirm the account model (parent's Apple ID, not the child's) satisfies COPPA — document the rationale in `docs/coppa-rationale.md`

---

## Backlog / Post-v1

These items are captured but explicitly out of scope for v1.

| ID | Title |
|---|---|
| KT-B01 | Dark mode support |
| KT-B02 | Multiple child profiles per family |
| KT-B03 | Custom XP values per todo |
| KT-B04 | Push notification reminders (morning/evening) |
| KT-B05 | Parent dashboard with CloudKit web (icloud.com) |
| KT-B06 | Biometric PIN unlock |
| KT-B07 | Localisation (i18n) |
| KT-B08 | iPad-optimised split-view layout |
| KT-B09 | Multiplayer streaks (sibling rivalry mode) |
| KT-B10 | Multipeer Connectivity fallback (when both devices present and online is unavailable) |
