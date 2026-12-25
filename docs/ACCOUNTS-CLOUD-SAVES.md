# LifeCraft accounts and cloud saves (Supabase)

Status: built on branch `lily/logins-dec24` for review. Not deployed. Live site unchanged.

## Backend
- Supabase project `lifecraft` (ref `uefeiyormazjkezkvldj`), region `ca-central-1` (Canada), free plan, $0/month.
- Only the publishable key is in `account.js`. Never put the secret/service key or database password in the repo.

## Tables (migration `logins_profiles_saves`)
- `public.profiles`: `user_id` (= `auth.users.id`, the stable player id), `display_name`, `class_name`, `level`, `visible_to_others` (default false), `updated_at`. No email, no location.
  Kept apart from the private save so the later "players see each other" work (Supabase Realtime) can open read access to visible profiles only, without touching saves.
- `public.saves`: `user_id`, `data` (jsonb, max about 3 MB), `version`, `updated_at`.
- Row-level security on both: a signed-in player can select, insert, update and delete only rows where `user_id = auth.uid()`. `anon` has no access.
- `put_save(p_data, p_expected_version)`: security invoker compare-and-swap. Writes only if the cloud version is the one the client last saw; otherwise returns `conflict = true` and writes nothing.
- `delete_own_account()`: security definer, deletes only `auth.uid()` from `auth.users`; profile and save go with it (on delete cascade). Callable by signed-in users only. The security advisor warns that signed-in users can execute a SECURITY DEFINER function; this is intended, because deleting an auth user needs it, and the function only ever deletes the caller.
- Next job (not built): live presence / seeing and adding players on the map with Supabase Realtime.

## Client (`account.js`, loaded lazily after boot from `index.html`)
- Guest play unchanged. Account panel appears in Options, above ACCOUNT TOOLS.
- Account save holds: `lifecraft.v1.sanctum`, `lifecraft.story.v1`, `lifecraft.commons` (sample players Mara Voss and Jon Hale removed), `lifecraft.worldextras.v1` (campfires, merchant, territory marks).
  Not synced: device settings (sound, vibration, scare level, intro seen), dev flags, map cache, last GPS fix.
- Email + password sign-in and sign-up. Magic-link button and Google button exist but are hidden behind `LC_ACCOUNT_CONFIG.emailLinks` / `LC_ACCOUNT_CONFIG.google`.
- First sign-in uploads the phone save if the account has none. A new phone with no progress loads the account save.
- If both have progress and differ, a chooser shows both (name, level, gold, XP, last played). The one not kept is stored in `lifecraft.account.backup` (last 3), restorable from Options.
- Sync: checks every 15 s, uploads only when the save changed; retries when back online and when the page is hidden. Offline play continues locally.
- Sign out keeps the phone save; if unsynced changes can't be uploaded, it asks first.

## Needed dashboard settings (cannot be changed with the connector)
1. Authentication → Sign In / Providers → Email: turn OFF "Confirm email". Otherwise sign-up sends a confirmation email, and Supabase's built-in sender only delivers to the organization's team members (limit about 2 emails/hour), so outside players could never confirm.
2. Authentication → URL Configuration: Site URL `https://dev3.lifecraft.world`; Redirect URLs `https://dev3.lifecraft.world/**`, `http://localhost:*/**`, `http://127.0.0.1:*/**`. Only needed for Google or magic links.

## Later: player market item ownership (design note only, not built)
Phone saves can be edited, so the cloud save must never be the proof that a player owns an item.
- Server-owned ledger: `item_instances` (id, item type, owner user_id, state: owned / listed / escrow / sold, created_by: game drop or trade, created_at) and an append-only `item_events` log (drop, trade, list, sale, with both user ids).
- Items that can be traded or sold for real money are minted by the server (for example a server function that records a drop), or validated by the server against plausible play, and get an instance id. Items that exist only in a save are not tradeable.
- Transfers happen only inside a server function (security definer, checks `auth.uid()`), atomically: both sides accept, ownership moves, listing closes. Clients can read their own instances but never write ownership directly.
- Real-money sales: payment confirmed by the payment provider's webhook on the server before ownership moves; the 15–25% developer share is recorded there.
- The save can show items, but the server ledger wins if they disagree.
