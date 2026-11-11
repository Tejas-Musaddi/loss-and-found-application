# FindMate Lost & Found Platform — REST API Documentation

Base URL: `http://localhost:8000/api`  
Interactive Swagger Docs: `http://localhost:8000/docs`  
OpenAPI Specification: `http://localhost:8000/openapi.json`

---

## Authentication & Authorization Architecture

- **Mechanism**: Bearer token authentication using Supabase JWTs.
- **Header**: `Authorization: Bearer <SUPABASE_JWT_ACCESS_TOKEN>`
- **User Roles**:
  - `MEMBER`: Registered campus student, faculty, or staff.
  - `ADMINISTRATOR`: Authorized campus administrator with claim moderation, audit, and role delegation rights.
  - `SECURITY`: Campus security officer with custody verification and physical item handover rights.
- **Public Endpoints**: Openly accessible without authentication.
- **Protected Endpoints**: Require a valid Supabase JWT.
- **Role-Gated Endpoints**: Require specific role claims (`require_admin`, `require_security`, or `require_admin_or_security`).

---

## Standard Error Response Format

All error responses adhere to the standard JSON structure:

```json
{
  "detail": "Descriptive human-readable error message"
}
```

Common HTTP status codes:
- `200 OK`: Successful operation with payload.
- `201 Created`: Resource successfully created.
- `400 Bad Request`: Validation failure or business rule violation.
- `401 Unauthorized`: Missing, expired, or malformed JWT token.
- `403 Forbidden`: Authenticated user lacks required role permissions.
- `404 Not Found`: Target resource does not exist.
- `422 Unprocessable Entity`: Request body failed schema validation.
- `500 Internal Server Error`: Server exception encountered.

---

## 1. Health & System Status

### `GET /api/health`
Verify server status, uptime, and database connectivity.

- **Auth Required**: No (Public)
- **Response `200 OK`**:
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "supabase": "connected"
}
```

---

## 2. Authentication & Profiles (`/api/auth`)

### `GET /api/auth/me`
Retrieve the authenticated user's profile and assigned role.

- **Auth Required**: Yes (`MEMBER`, `ADMINISTRATOR`, or `SECURITY`)
- **Response `200 OK`**:
```json
{
  "id": "e4b85c1e-84b2-45e6-99cf-0d9fa82d7931",
  "full_name": "Tejas Musaddi",
  "email": "tejas@campus.edu",
  "phone": "+1-555-0199",
  "role": "MEMBER",
  "student_id": "STU-88219",
  "department": "Computer Science & Engineering",
  "avatar_url": null,
  "created_at": "2026-11-10T14:22:00Z",
  "updated_at": "2026-11-10T14:22:00Z"
}
```

### `PATCH /api/auth/me`
Update the authenticated user's contact information and campus details.

- **Auth Required**: Yes (`MEMBER`, `ADMINISTRATOR`, or `SECURITY`)
- **Request Body**:
```json
{
  "full_name": "Tejas Musaddi",
  "phone": "+1-555-0199",
  "student_id": "STU-88219",
  "department": "Computer Science & Engineering",
  "avatar_url": "https://example.com/avatar.jpg"
}
```
- **Response `200 OK`**: Updated profile object.

---

## 3. Lost & Found Reports (`/api/reports`)

### `POST /api/reports`
File a new Lost or Found item report.

- **Auth Required**: Yes
- **Request Body**:
```json
{
  "type": "LOST",
  "title": "Midnight Blue Apple iPhone 15 Pro",
  "category": "ELECTRONICS",
  "description": "Lost near Main Campus Library 3rd Floor study desk. Black MagSafe case.",
  "location": "Main Campus Library, 3rd Floor",
  "date_occurred": "2026-11-11T09:30:00Z",
  "brand": "Apple",
  "color": "Midnight Blue",
  "primary_image_url": "https://supabase-storage.url/item-images/phone.jpg",
  "additional_image_urls": [],
  "private_details": "Lock screen wallpaper is an orange cat. Serial No: F2LL9941X"
}
```
- **Response `201 Created`**:
```json
{
  "id": "9a38ef20-cb92-4f91-8869-d45a90967db2",
  "reporter_id": "e4b85c1e-84b2-45e6-99cf-0d9fa82d7931",
  "type": "LOST",
  "status": "OPEN",
  "title": "Midnight Blue Apple iPhone 15 Pro",
  "category": "ELECTRONICS",
  "description": "Lost near Main Campus Library 3rd Floor study desk. Black MagSafe case.",
  "location": "Main Campus Library, 3rd Floor",
  "date_occurred": "2026-11-11T09:30:00Z",
  "brand": "Apple",
  "color": "Midnight Blue",
  "primary_image_url": "https://supabase-storage.url/item-images/phone.jpg",
  "additional_image_urls": [],
  "created_at": "2026-11-11T09:45:00Z",
  "updated_at": "2026-11-11T09:45:00Z"
}
```

### `GET /api/reports`
Search and list community reports with multi-criteria filtering and pagination.

- **Auth Required**: No (Public)
- **Query Parameters**:
  - `type` (optional): `LOST` or `FOUND`
  - `category` (optional): `ELECTRONICS`, `KEYS`, `WALLETS_CARDS`, `BAGS_BACKPACKS`, `CLOTHING`, `BOOKS_STATIONERY`, `JEWELRY_ACCESSORIES`, `SPORTS_EQUIPMENT`, `DOCUMENTS_IDS`, `OTHER`
  - `query` (optional): Keyword search matching title, description, brand, or location.
  - `status` (optional, default: `OPEN`): Report status.
  - `location` (optional): Location filter string.
  - `brand` (optional): Item brand filter.
  - `color` (optional): Item color filter.
  - `date_from` (optional): ISO 8601 start timestamp.
  - `date_to` (optional): ISO 8601 end timestamp.
  - `limit` (optional, default: `20`, max: `100`): Results per page.
  - `offset` (optional, default: `0`): Pagination offset.
- **Privacy Note**: `private_details` is strictly excluded from response payloads on this endpoint.
- **Response `200 OK`**:
```json
{
  "total": 42,
  "limit": 20,
  "offset": 0,
  "items": [
    {
      "id": "9a38ef20-cb92-4f91-8869-d45a90967db2",
      "reporter_id": "e4b85c1e-84b2-45e6-99cf-0d9fa82d7931",
      "type": "LOST",
      "status": "OPEN",
      "title": "Midnight Blue Apple iPhone 15 Pro",
      "category": "ELECTRONICS",
      "location": "Main Campus Library, 3rd Floor",
      "date_occurred": "2026-11-11T09:30:00Z",
      "created_at": "2026-11-11T09:45:00Z"
    }
  ]
}
```

### `GET /api/reports/{id}`
Retrieve a single report by ID.

- **Auth Required**: No (Public)
- **Role-Aware Response Logic**:
  - If the requester is unauthenticated or a general user: `private_details` is masked as `null` or omitted.
  - If the requester is the original reporter, an `ADMINISTRATOR`, or a `SECURITY` officer: full `private_details` and confidential verification proofs are returned.
- **Response `200 OK`**:
```json
{
  "id": "9a38ef20-cb92-4f91-8869-d45a90967db2",
  "reporter_id": "e4b85c1e-84b2-45e6-99cf-0d9fa82d7931",
  "reporter_name": "Tejas Musaddi",
  "reporter_email": "tejas@campus.edu",
  "type": "LOST",
  "status": "OPEN",
  "title": "Midnight Blue Apple iPhone 15 Pro",
  "category": "ELECTRONICS",
  "description": "Lost near Main Campus Library 3rd Floor study desk. Black MagSafe case.",
  "location": "Main Campus Library, 3rd Floor",
  "date_occurred": "2026-11-11T09:30:00Z",
  "brand": "Apple",
  "color": "Midnight Blue",
  "primary_image_url": "https://supabase-storage.url/item-images/phone.jpg",
  "additional_image_urls": [],
  "private_details": "Lock screen wallpaper is an orange cat. Serial No: F2LL9941X",
  "created_at": "2026-11-11T09:45:00Z",
  "updated_at": "2026-11-11T09:45:00Z"
}
```

### `PATCH /api/reports/{id}`
Update an existing report.

- **Auth Required**: Yes (Must be original reporter or `ADMINISTRATOR`)
- **Request Body**:
```json
{
  "title": "Updated Title",
  "description": "Updated description with more details.",
  "status": "RESOLVED"
}
```
- **Response `200 OK`**: Updated report object.

### `DELETE /api/reports/{id}`
Close or remove a report.

- **Auth Required**: Yes (Must be original reporter or `ADMINISTRATOR`)
- **Response `200 OK`**:
```json
{
  "message": "Report deleted successfully"
}
```

### `GET /api/me/reports`
Retrieve reports submitted by the authenticated user.

- **Auth Required**: Yes
- **Response `200 OK`**: Array of report objects submitted by user.

---

## 4. Weighted Matching Engine (`/api/matches`)

### `GET /api/reports/{id}/matches`
Execute real-time multi-attribute matching for a specified report against all reciprocal items.

- **Auth Required**: Yes (Reporter, `ADMINISTRATOR`, or `SECURITY`)
- **Matching Weights**:
  - Category Match: 30%
  - Text Similarity: 30%
  - Location Proximity: 20%
  - Temporal Proximity: 15%
  - Attribute Overlap (Color, Brand): 5%
- **Query Parameters**:
  - `min_score` (optional, default: `40.0`): Cutoff threshold (0–100).
  - `limit` (optional, default: `10`): Max candidates.
- **Response `200 OK`**:
```json
{
  "report_id": "9a38ef20-cb92-4f91-8869-d45a90967db2",
  "total_matches": 1,
  "matches": [
    {
      "id": "m1",
      "matched_report": {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "type": "FOUND",
        "title": "iPhone 15 Pro Blue Found in Library",
        "category": "ELECTRONICS",
        "location": "Library 3rd Floor Desk 12",
        "date_occurred": "2026-11-11T10:00:00Z",
        "primary_image_url": "https://supabase-storage.url/item-images/found-phone.jpg"
      },
      "score": 92.5,
      "breakdown": {
        "category_score": 30.0,
        "text_score": 25.5,
        "location_score": 18.0,
        "date_score": 14.0,
        "attribute_score": 5.0
      },
      "explanations": [
        "Category exactly matches 'ELECTRONICS' (+30 pts)",
        "Titles share 3 high-significance keywords (+25.5 pts)",
        "Same building area: 'Library 3rd Floor' (+18 pts)",
        "Found within 30 minutes of reported loss (+14 pts)",
        "Both items specify brand 'Apple' and color 'Blue' (+5 pts)"
      ]
    }
  ]
}
```

### `POST /api/matches/{id}/feedback`
Submit user relevance feedback to improve ranking accuracy.

- **Auth Required**: Yes
- **Request Body**:
```json
{
  "candidate_report_id": "550e8400-e29b-41d4-a716-446655440000",
  "is_relevant": true,
  "comment": "Exact match for my missing device!"
}
```
- **Response `200 OK`**:
```json
{
  "status": "success",
  "message": "Feedback recorded"
}
```

---

## 5. Ownership Claims Workflow (`/api/claims`)

### `POST /api/reports/{id}/claims`
File an ownership claim against a `FOUND` item.

- **Auth Required**: Yes (`MEMBER`)
- **Request Body**:
```json
{
  "proof_description": "Device has serial number F2LL9941X and an orange cat wallpaper.",
  "proof_image_urls": [
    "https://supabase-storage.url/claim-proofs/receipt_apple.pdf"
  ]
}
```
- **Response `201 Created`**:
```json
{
  "id": "c1a2b3c4-d5e6-7f8a-9b0c-1d2e3f4a5b6c",
  "report_id": "550e8400-e29b-41d4-a716-446655440000",
  "claimant_id": "e4b85c1e-84b2-45e6-99cf-0d9fa82d7931",
  "status": "SUBMITTED",
  "proof_description": "Device has serial number F2LL9941X and an orange cat wallpaper.",
  "created_at": "2026-11-11T10:15:00Z"
}
```

### `GET /api/me/claims`
List all claims filed by the authenticated user.

- **Auth Required**: Yes
- **Response `200 OK`**: Array of user claims with report summaries.

### `GET /api/reports/{id}/claims`
List all claims filed on a report.

- **Auth Required**: Yes (Reporter, `ADMINISTRATOR`, or `SECURITY`)
- **Response `200 OK`**: Array of claim objects.

### `PATCH /api/admin/claims/{id}/decision`
Review, approve, or reject an ownership claim.

- **Auth Required**: Yes (`ADMINISTRATOR` or `SECURITY`)
- **Request Body**:
```json
{
  "status": "APPROVED",
  "notes": "Verified against original purchase invoice and matching serial number."
}
```
- **Status Options**: `APPROVED`, `REJECTED`, `UNDER_REVIEW`
- **Side Effect**: On `APPROVED`, report status transitions to `MATCHED` or `CLAIMED`.
- **Response `200 OK`**: Updated claim object.

### `POST /api/claims/{id}/withdraw`
Withdraw a pending claim.

- **Auth Required**: Yes (Original Claimant)
- **Response `200 OK`**:
```json
{
  "status": "WITHDRAWN",
  "message": "Claim successfully withdrawn"
}
```

---

## 6. Physical Recovery & Custody Handover (`/api/recoveries`)

### `POST /api/claims/{id}/handover`
Record the physical custody handover and identity verification of an approved item.

- **Auth Required**: Yes (`SECURITY` or `ADMINISTRATOR`)
- **Request Body**:
```json
{
  "verification_method": "GOVERNMENT_PHOTO_ID",
  "id_reference": "DL-***8821",
  "handover_notes": "Claimant produced matching driving license and unlocked the iPhone with passcode.",
  "officer_signature_ref": "OFFICER_BADGE_4410",
  "recipient_signature_ref": "CLAIMANT_SIG_TOKEN"
}
```
- **Side Effects**:
  - Claim transitions to `HANDOVER_COMPLETE`.
  - Item report transitions to `RECOVERED`.
  - Recovery audit record created with timestamp and security officer ID.
- **Response `200 OK`**:
```json
{
  "recovery_id": "rec-8831920",
  "claim_id": "c1a2b3c4-d5e6-7f8a-9b0c-1d2e3f4a5b6c",
  "report_id": "550e8400-e29b-41d4-a716-446655440000",
  "security_officer_id": "sec-0012",
  "status": "COMPLETED",
  "completed_at": "2026-11-11T11:00:00Z"
}
```

### `GET /api/admin/recoveries`
Retrieve the physical handover audit trail.

- **Auth Required**: Yes (`ADMINISTRATOR` or `SECURITY`)
- **Response `200 OK`**: Array of historical handover records.

---

## 7. FindMate AI Assistant (`/api/chat`)

### `POST /api/chat/sessions`
Initialize a new conversational AI session.

- **Auth Required**: Yes
- **Request Body**:
```json
{
  "title": "Lost Wallet Assistant"
}
```
- **Response `201 Created`**:
```json
{
  "session_id": "chat-sess-9912",
  "title": "Lost Wallet Assistant",
  "created_at": "2026-11-11T11:10:00Z"
}
```

### `GET /api/chat/sessions`
List chat sessions for the authenticated user.

- **Auth Required**: Yes
- **Response `200 OK`**: Array of user chat session metadata.

### `GET /api/chat/sessions/{id}/messages`
Retrieve message history for a specific chat session.

- **Auth Required**: Yes (Session Owner)
- **Response `200 OK`**: Array of structured chat messages (`role`, `content`, `tool_calls`, `created_at`).

### `POST /api/chat/sessions/{id}/messages`
Send a user prompt to FindMate and receive the AI response with executed tools.

- **Auth Required**: Yes (Session Owner)
- **Request Body**:
```json
{
  "message": "Did anyone turn in a blue water bottle near the gym today?"
}
```
- **Response `200 OK`**:
```json
{
  "session_id": "chat-sess-9912",
  "role": "assistant",
  "content": "I searched the campus database and found 1 matching water bottle logged at the Gym Reception at 8:45 AM today. Would you like me to guide you to filing an ownership claim?",
  "executed_tools": [
    {
      "name": "search_found_items",
      "args": {
        "query": "blue water bottle",
        "location": "gym"
      },
      "result_summary": "1 match found: 'Hydro Flask Cobalt 32oz' at Student Recreation Gym"
    }
  ],
  "suggested_actions": [
    {
      "label": "View Gym Water Bottle",
      "action": "NAVIGATE",
      "target": "/pages/item-detail.html?id=rep-gym-01"
    },
    {
      "label": "File Ownership Claim",
      "action": "MODAL",
      "target": "claim_modal"
    }
  ]
}
```

---

## 8. Administrator & Security Dashboards

### `GET /api/admin/dashboard`
Aggregated platform metrics and analytics.

- **Auth Required**: Yes (`ADMINISTRATOR`)
- **Response `200 OK`**:
```json
{
  "total_reports": 128,
  "active_lost": 45,
  "active_found": 38,
  "total_recovered": 45,
  "recovery_rate_percent": 54.2,
  "pending_claims": 6,
  "total_users": 312
}
```

### `GET /api/admin/users`
List community members with roles and activity metrics.

- **Auth Required**: Yes (`ADMINISTRATOR`)
- **Query Parameters**: `query`, `role`, `limit`, `offset`
- **Response `200 OK`**: Paginated list of user profiles.

### `PATCH /api/admin/users/{id}/role`
Elevate or change a member's authorization role.

- **Auth Required**: Yes (`ADMINISTRATOR`)
- **Request Body**:
```json
{
  "role": "SECURITY"
}
```
- **Role Options**: `MEMBER`, `ADMINISTRATOR`, `SECURITY`
- **Response `200 OK`**: Updated profile object.

### `GET /api/admin/reports`
Full unmasked report management view for administrative moderation.

- **Auth Required**: Yes (`ADMINISTRATOR`)
- **Response `200 OK`**: Unmasked reports list with moderation flags.

### `GET /api/security/custody`
List items approved for claim handover currently awaiting physical security collection.

- **Auth Required**: Yes (`SECURITY` or `ADMINISTRATOR`)
- **Response `200 OK`**: Array of items ready for physical identity verification and handover.
