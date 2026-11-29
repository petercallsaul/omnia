# Financial Ledgers, Double-Entry Accounting & Reconciliation

Load this module whenever building wallets, balances, payouts, escrow, marketplace splits, invoicing, billing credits, or financial settlement systems.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **Single-Row Mutable Balance (`UPDATE accounts SET balance = balance - 50`)**:
   - Storing money only as a mutable column with no immutable audit trail makes race conditions, partial refunds, chargebacks, and off-by-one bugs completely untraceable. You cannot reconstruct *why* an account holds `$42.10` or prove financial integrity to auditors.
2. **Updating or Deleting `posted` Ledger Entries**:
   - Mutating a settled ledger line (`UPDATE entries SET amount_cents = ...` or `DELETE`) breaks immutability, corrupts historical period closes, and makes reconciliation against bank/PSP statements impossible.
3. **Unbalanced Multi-Currency Entries & Floating-Point Arithmetic**:
   - Allowing a transaction where `sum(debits) != sum(credits)` (or summing USD cents with EUR cents without currency isolation!) silently creates or destroys money out of thin air.
4. **Global Row-Lock Contention on Hot Omnibus / Platform Revenue Accounts**:
   - Wrapping every user checkout inside `SELECT * FROM accounts WHERE id = 'platform_fee_account' FOR UPDATE` serializes the entire platform's global TPS onto ONE single database row lock, causing cascading lock timeouts under normal traffic!
5. **Missing Clearing-Account Zeroing & Timezone-Misaligned Daily Reconciliation**:
   - Leaving in-flight PSP settlements untracked in clearing accounts masks silent failed payouts; running daily reconciliation against UTC midnight while the bank/PSP settles on `America/New_York` (`EST/EDT`) or `Europe/London` creates phantom mismatches every single day!

---

## 2. Production Code Guardrails & Reference Snippets

### A. Append-Only Double-Entry Schema + Per-Currency Balance Invariant
```sql
CREATE TABLE ledger_accounts (
  id TEXT PRIMARY KEY,
  currency CHAR(3) NOT NULL,
  normal_balance TEXT NOT NULL CHECK (normal_balance IN ('debit', 'credit')),
  allow_negative BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE ledger_transactions (
  id UUID PRIMARY KEY,
  idempotency_key TEXT NOT NULL UNIQUE,
  status TEXT NOT NULL CHECK (status IN ('pending', 'posted', 'archived')),
  reverses_transaction_id UUID REFERENCES ledger_transactions(id),
  description TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE ledger_entries (
  id UUID PRIMARY KEY,
  transaction_id UUID NOT NULL REFERENCES ledger_transactions(id),
  account_id TEXT NOT NULL REFERENCES ledger_accounts(id),
  currency CHAR(3) NOT NULL,
  direction TEXT NOT NULL CHECK (direction IN ('debit', 'credit')),
  amount_cents BIGINT NOT NULL CHECK (amount_cents > 0), -- Always positive integer minor units!
  status TEXT NOT NULL CHECK (status IN ('pending', 'posted', 'archived')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Enforce immutability via DB trigger: forbid DELETE always; forbid any UPDATE when OLD.status != 'pending';
-- when transitioning from 'pending' -> 'posted' | 'archived', forbid mutating amount_cents, account_id, direction, or currency.
-- Corrections to posted entries ALWAYS append a new reversing/adjusting transaction referencing reverses_transaction_id.
```

### B. Double-Entry Validation + Ordered Locking vs Hot Omnibus Accounts
```ts
interface EntryInput {
  accountId: string;
  currency: string;
  direction: "debit" | "credit";
  amountCents: number; // Strictly positive safe integer
}

export function assertBalancedPerCurrency(entries: EntryInput[]) {
  if (entries.length < 2) throw new Error("Double-entry requires >= 2 entries");
  const netByCurrency = new Map<string, bigint>();
  for (const e of entries) {
    if (!Number.isSafeInteger(e.amountCents) || e.amountCents <= 0) {
      throw new Error("Entry amountCents must be a positive safe integer");
    }
    const delta = e.direction === "debit" ? BigInt(e.amountCents) : -BigInt(e.amountCents);
    netByCurrency.set(e.currency, (netByCurrency.get(e.currency) ?? 0n) + delta);
  }
  for (const [currency, net] of netByCurrency) {
    if (net !== 0n) {
      throw new Error(`Unbalanced ledger transaction for ${currency}: net=${net}`);
    }
  }
}
```
- **Selective Locking (Avoid Hot Omnibus Contention)**:
  - Lock ONLY balance-constrained **user/wallet accounts** synchronously with `SELECT ... FOR UPDATE` **sorted alphabetically by `account_id`** (prevents AB-BA deadlocks!).
  - Do **NOT** `FOR UPDATE` lock hot system omnibus/revenue/clearing accounts (`platform_fees`, `stripe_clearing`) during high-concurrency user transactions! Instead, append entries directly (or shard hot system sub-accounts `platform_fees_shard_00..31` / compute balance asynchronously in materialized rollups).
- **Two-Phase Balances (`pending` -> `posted` / `archived`)**:
  - Authorization/payout hold creates a `pending` transaction (reduces `available_balance`, preserves `posted_balance`); settlement posts it (`posted`), cancellation/expiry transitions it to `archived` (or posts a reversing entry if already `posted`).

### C. Clearing-Account Zeroing & Daily Bank/PSP Reconciliation
- **Clearing-Account Zeroing Invariant**: For every settlement/clearing account (e.g. `stripe_payouts_clearing`), monitor aging net balances (`SUM(debits) - SUM(credits)` grouped by payout/settlement batch). Any batch not netting to `0` past expected settlement SLA (`T+2`) triggers an automated completeness alert!
- **Timezone-Aligned Daily Reconciliation**: Run automated daily reconciliation jobs joining internal `ledger_entries` against bank/PSP settlement reports strictly using the **bank/processor's native cutoff timezone** (e.g., `America/New_York` 17:00 cutoffs), classifying discrepancies into: missing internal entry, missing external settlement, fee mismatch, or unrecorded chargeback/reversal.

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **Integer Minor Units & Zero Floats**: All amounts stored as positive `BIGINT` minor units (cents) with explicit `CHAR(3)` currency.
- [ ] **Balanced & Immutable**: `sum(debits) == sum(credits)` enforced per currency; `posted` rows immutable (reversals only via compensating transaction with `reverses_transaction_id`).
- [ ] **Two-Phase & Deadlock-Safe Locking**: `pending -> posted / archived` supported; synchronous `FOR UPDATE` sorted deterministically by `account_id` on user accounts only; zero global lock on hot omnibus/fee accounts.
- [ ] **Reconciliation & Clearing Invariants**: Automated clearing-account zeroing alerts and daily bank/PSP reconciliation aligned to processor cutoff timezone.

---

## 4. Verification & Ecosystem Tools

- **Database Invariant Testing**: Concurrency stress tests (`Promise.all` parallel transfers across overlapping user pairs verifying zero deadlocks, zero negative overdrafts, and global `sum(debits) == sum(credits)` invariants).
- **Reference Standards**: Modern Treasury *How to Build a Ledger* / *Enforcing Immutability*, TigerBeetle Double-Entry Architecture, Stripe Balance Transactions & Reconciliation Guides.
