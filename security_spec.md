# ShaadiVastra Firestore Security Specification (Phase 0 TDD)

## 1. Data Invariants
1. **Default Deny**: Any unmatched path in Firestore is denied for all reads and writes.
2. **Storefront Branding Integrity**: `/stores/{storeId}` is readable by single-document `get` so visitors and kiosk TVs render white-label branding without signing in, but only verified showroom admins (`isAdmin()`) may create, update, or delete store configs.
3. **Counter SKU Integrity**: `/customOutfits/{outfitId}` enforces strict field keys, bounded thumbnail size (`<= 260000` chars), positive pricing, and `published == true` on public list queries. Writes are strictly limited to verified admins.
4. **PII Isolation on Bookings**: `/bookings/{bookingId}` contains customer name and phone number. Only the verified booking owner (`ownerUid == request.auth.uid`) or verified admin may read a booking. Blanket `list` is prohibited; `list` enforces `isBootstrapAdmin() || resource.data.ownerUid == request.auth.uid`.
5. **Terminal State Locking on Bookings**: Once a booking reaches `completed` or `cancelled`, non-admin owners can no longer modify it; admins retain override capability for showroom reconciliation.
6. **Append-Only Usage Metering**: `/usageEvents/{eventId}` contains zero customer PII or photos, requires verified user creation matching `createdBy == request.auth.uid`, and forbids all updates and deletes.
7. **Zero Self-Assigned Privileges**: `/users/{uid}` has no writable role fields, and `/admins/{uid}` is exclusively writable by the verified bootstrap owner (`hforever@gmail.com`).
8. **Temporal Integrity**: All `createdAt` and `updatedAt` timestamps must strictly equal `request.time`, and `createdAt` / `ownerUid` / `createdBy` are immutable after creation.

## 2. The "Dirty Dozen" Adversarial Payloads (Must All Be Denied)
1. **Unauthenticated Store Overwrite**: Unauthenticated client attempts `UPDATE /stores/flagship` with `{ storeName: "Hacked Store" }` -> `PERMISSION_DENIED`.
2. **Email Spoofing Admin Bypass**: Authenticated user with `email: "hforever@gmail.com"` and `email_verified: false` attempts `UPDATE /stores/flagship` -> `PERMISSION_DENIED`.
3. **Shadow Field Injection on Booking Create**: Verified user creates `/bookings/BK-999` with valid fields plus ghost field `{ isAdminOverride: true }` -> `PERMISSION_DENIED`.
4. **Cross-Tenant PII Theft (`get`)**: Verified User B attempts `GET /bookings/BK-USER-A` owned by User A -> `PERMISSION_DENIED`.
5. **Blanket Booking Scrape (`list`)**: Non-admin verified user queries `/bookings` without filtering `ownerUid == request.auth.uid` -> `PERMISSION_DENIED`.
6. **Identity Spoofing on Booking Create**: Verified User A submits `/bookings/BK-101` with `ownerUid: "user-b-uid"` -> `PERMISSION_DENIED`.
7. **Terminal State Tampering**: Verified non-admin owner attempts to change a `completed` booking back to `pending` -> `PERMISSION_DENIED`.
8. **Value Poisoning on Booking Update**: Verified non-admin owner attempts to update `totalAmount: 1` along with `status: "cancelled"` -> `PERMISSION_DENIED`.
9. **ID Poisoning Attack**: Verified user creates `/bookings/<200-char-invalid-id$!>` -> `PERMISSION_DENIED`.
10. **Client Timestamp Forgery**: Verified user creates `/usageEvents/ev-1` with client-supplied past timestamp instead of `serverTimestamp()` (`request.time`) -> `PERMISSION_DENIED`.
11. **Privilege Escalation on User Profile**: Verified user writes `{ role: "admin", isAdmin: true }` to `/users/{uid}` or attempts `CREATE /admins/{uid}` -> `PERMISSION_DENIED`.
12. **Denial-of-Wallet Oversized SKU Payload**: Verified admin or user attempts to write a `500000`-char string to `/customOutfits/SKU-1` `imageUrl` or `2000`-char `title` -> `PERMISSION_DENIED`.
