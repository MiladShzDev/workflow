# Request Lifecycle Contract

## State Machine
```text
created → queued → running → completed
                     ├→ failed
                     └→ cancelled
```

`completed`, `failed`, `cancelled` terminal هستند.

## Ownership
RequestStateManager منبع state، RequestStore مسئول persistence، RequestWorker مسئول execution control است.

## Concurrency
RequestWorker با semaphore bounded concurrency را enforce می‌کند. انتظار semaphore در `queued` باقی می‌ماند.

## Cancellation
Cancellation باید در queued و running قابل اعمال باشد و cancellation نباید به completed تبدیل شود.

## Timeout
Execution timeout باید taskهای مرتبط را cleanup کند و semaphore/resourceها را آزاد نگه دارد.

## Invariants
No orphan task، no duplicate execution، no terminal-state regression.
