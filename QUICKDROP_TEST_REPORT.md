# QuickDrop QA Test Report

**Test date:** 2026-10-28 (Asia/Kolkata)
**Scope:** Android client, Flask backend, automated backend regression suite, build and device-startup diagnostics.

## A. Executive Summary

| Item | Result |
|---|---|
| Android build | PASS — `assembleDebug` completed successfully |
| Android unit tests | PASS — 1 passed, 0 failed |
| Backend automated tests | PASS — 23 passed, 0 failed |
| Fresh APK | Created: `app/build/outputs/apk/debug/app-debug.apk` at 18:33:12 IST |
| Emulator/app-launch UI test | BLOCKED — Android Debug Bridge could not start |
| End-to-end sender/partner test | BLOCKED — app could not be installed and the supplied deployed-account credentials could not be verified |
| Final verdict | **BLOCKED** |

Totals are evidence-based: **24 passed, 0 failed, 3 blocked test areas, and UI flows not tested on-device**. A passing build and backend tests do not prove the Android UI flows.

## B. Environment

- OS shell: Windows / PowerShell; project uses Android Gradle Plugin with Java/XML Android client and Flask/Python backend.
- Android configuration: min SDK 24, target/compile SDK 36, Java 11 source/target.
- JDK used for Gradle: Android Studio bundled JBR at `C:\Program Files\Android\Android Studio\jbr`.
- Build command: `gradlew.bat assembleDebug testDebugUnitTest --no-daemon` with a project-local Gradle cache.
- Build evidence: `BUILD SUCCESSFUL in 5m 56s`; Gradle report recorded 1 test, 0 failures, 100% successful.
- Configured AVD: `Medium_Phone` (Android 37.1, Google APIs Play Store, x86_64). Emulator compatibility checks passed for hypervisor and disk; it warned that 16,384 MiB RAM was recommended while 16,202 MiB was available.
- Backend: Flask + MongoDB-compatible test database implementation. Automated tests use test configuration; no live MongoDB Atlas data was changed.

### Device-launch blocker

`adb.exe` could not start its daemon and emitted:

```
fdevent_poll.cpp:62 failed to create fdevent interrupt socketpair: Invalid argument
could not read ok from ADB Server
adb.exe: failed to check server version: cannot connect to daemon
```

The first emulator start also exposed a stale AVD lock. The verified stale `multiinstance.lock` was removed, but subsequent starts still reported a conflicting per-instance lock and ADB remained unavailable. Therefore no APK installation, Logcat capture, screenshot, UI hierarchy, or performance trace could be honestly collected.

## C. Test Accounts

| Role | Account |
|---|---|
| Sender | `******1111` |
| Delivery partner | `******2222` |

The Android login screen is a demo OTP flow: it requires OTP `1234` and submits the fixed demo password to the backend. The supplied accounts were not created, modified, or guessed against. Their deployed-backend password/availability could not be verified without a working device installation.

## D. Test Cases

| Test ID | Role/Screen | Action/Event | Expected Result | Actual Result | Status | Severity |
|---|---|---|---|---|---|---|
| AND-001 | Android build | Assemble debug APK | Compilation succeeds | Build successful; fresh debug APK produced | PASS | — |
| AND-002 | Android unit tests | Run `testDebugUnitTest` | Tests pass | 1/1 passed, 0 failed | PASS | — |
| API-001 | Authentication | Duplicate signup | Duplicate phone rejected | Passed backend regression test | PASS | — |
| API-002 | Sender order | Create order + pickup OTP | Order and OTP created | Passed backend regression test | PASS | — |
| API-003 | Sender payment | Pay order and initialise matching deadline | Status becomes `MATCHING`; five-minute deadline is stored | Passed backend regression test | PASS | — |
| API-004 | Matching/refund | Expire unaccepted delivery | Status expires and demo refund recorded once | Passed concurrency/payment regression tests | PASS | — |
| API-005 | Partner | Accept/order-state actions | Atomic acceptance and one active delivery behavior | Passed concurrency regression tests | PASS | — |
| API-006 | Partner pickup | Verify correct/incorrect/expired pickup OTP | Valid succeeds; invalid/expired rejected; repeat is idempotent | Passed 4 OTP regression tests | PASS | — |
| API-007 | Partner delivery | Complete before pickup | Invalid transition rejected | Passed backend regression test | PASS | — |
| API-008 | Receiver tracking | Token tracking and delivery OTP visibility | Tracking works; delivery OTP is hidden until pickup | Passed backend regression test | PASS | — |
| API-009 | Feedback | Repeat submission | Duplicate feedback rejected | Passed backend regression test | PASS | — |
| API-010 | Security/RBAC | Anonymous/incorrect-role/admin endpoint access | 401/403 enforced; admin access allowed | Passed 3 security regression tests | PASS | High |
| API-011 | Security/ownership | Sender and partner cross-order access | IDOR and partner takeover attempts rejected | Passed 2 security regression tests | PASS | High |
| API-012 | Security/OTP | Repeated invalid OTP | Fourth failed attempt receives 429 | Passed targeted security regression test | PASS | High |
| API-013 | Profile | Update profile/email | Data saved and returned | Passed backend regression test | PASS | — |
| UI-001 | Login/signup | Sender and partner login with supplied accounts | Login and dashboard navigation | Not run: APK could not be installed through unavailable ADB | BLOCKED | High |
| UI-002 | Sender UI | Form validation, locations, payment, tracking, history, profile/logout, feedback | Correct response/navigation/persistence | Not run: device blocker | BLOCKED | High |
| UI-003 | Partner UI | Availability, requests, accept, status actions, history/profile/earnings | Correct response/navigation/persistence | Not run: device blocker | BLOCKED | High |
| E2E-001 | Sender → partner → receiver | Full delivery lifecycle | Consistent persisted lifecycle and anonymous tracking | API portions covered by automated tests; no two-account app run | BLOCKED | High |
| UX-001 | Android UI | Layout, keyboard, orientation, tap handling, ANR/crash, loading/error states | No regressions | Not run: device blocker | BLOCKED | Medium |

## E. Bugs Found

### ENV-001 — ADB daemon cannot start (blocker)

- **Screen/action:** Device installation and all interactive Android tests.
- **Reproduction:** Run `adb devices` with the installed Android SDK platform tools.
- **Expected:** ADB server starts and lists the configured AVD.
- **Actual:** ADB terminates with `fdevent_poll.cpp:62 failed to create fdevent interrupt socketpair: Invalid argument` and cannot connect to its daemon.
- **Severity:** High (test-environment blocker; not an application-code defect).
- **Fix:** Pending environment repair. Restart/repair the platform-tools ADB installation and any conflicting system service, then start ADB and verify `adb devices` before rerunning device tests.

### ENV-002 — Stale/conflicting AVD instance locks (blocker)

- **Screen/action:** `Medium_Phone` emulator startup.
- **Reproduction:** Start `emulator.exe -avd Medium_Phone`.
- **Expected:** The selected AVD starts.
- **Actual:** Emulator reports multiple instances of the same AVD. A verified old `multiinstance.lock` was removed, but current per-instance locks continued to prevent a usable test instance.
- **Severity:** Medium (test-environment blocker).
- **Fix:** Pending environment cleanup after confirming no emulator process remains; do not remove current locks while an emulator might be active.

### QA-001 — Demo authentication is not suitable for proving the supplied-account workflow

- **Screen/action:** Login.
- **Expected:** Test credentials/procedure are documented and can be used to verify both specified accounts.
- **Actual:** `LoginFragment` auto-fills OTP `1234` and sends fixed password `password123`; no provisioned-password evidence for the requested accounts is present in the repository. This is a demo implementation, not an OTP service.
- **Severity:** Medium (testability/security-release risk; not changed to avoid weakening authentication).
- **Fix:** Pending product decision: provision non-production test accounts through the backend or implement a real test OTP provider with documented test mode.

## F. Fixes and Regression Results

No application source files were changed. The working tree already contained unrelated, pre-existing edits in Android and backend files, so modifying auth or workflow code without a reproducible on-device defect would risk overwriting user work.

The only local environment remediation was removal of the verified stale AVD `multiinstance.lock`; it did not resolve the ADB failure. Regression evidence is the successful Android build/unit-test result and 23 successful backend tests.

## G. End-to-End Delivery Test

The backend test suite exercised the lifecycle components: sender order creation, demo payment, matching/expiry/refund, partner acceptance, pickup OTP verification, prohibited early completion, delivery OTP exposure via tracking, and idempotent repeat operations.

The required real two-account Android sequence (sender `******1111` → partner `******2222` → receiver tracking link) is **not passed**. It was not executed because the APK could not be installed through ADB and account provisioning could not be confirmed.

## H. Remaining Issues

1. Repair ADB and clear only confirmed-stale AVD locks, then install the fresh APK and collect screenshots, UI state, Logcat, and performance evidence.
2. Confirm non-production account provisioning for the supplied masked accounts; do not guess credentials or bypass authentication.
3. Rerun all interactive sender/partner controls, including repeated-tap behavior, network failures, payment failure handling, rotation, keyboard overlap, and persistence after restart.
4. Re-run the complete delivery with one disposable request after device access is restored.

## I. Final Verdict

**BLOCKED.** The codebase has strong automated evidence for build health and the tested backend lifecycle/security behaviors, but the requested Android UI and two-account end-to-end execution could not be performed. The ADB/emulator environment must be made usable before release approval.
