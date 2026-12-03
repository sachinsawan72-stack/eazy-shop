# MY shope Eazy — 12-module unified marketplace

This is one Django project containing all 12 business modules in one codebase.

## The 12 modules included
1. Storefront, product catalogue and search.
2. Customer registration, login, profile and order history.
3. Invite-only seller onboarding.
4. Admin control through Django Admin, seller/product approval and custom per-seller commission.
5. Cart, addresses, checkout and order records.
6. Razorpay order creation and signature verification (UPI/cards/net banking depend on Razorpay account/payment-method enablement).
7. Seller payable ledger by order and seller; actual automatic settlement transfer is not enabled.
8. Shipment records and tracking status.
9. Return requests and refund request records; actual gateway refund call is not enabled.
10. Invoice data and admin sales report; GST tax calculations need tax professional configuration.
11. In-app/email notification foundation; SMS provider integration is not configured.
12. Basic security settings, throttling, deployment blueprint and run instructions; independent security audit and production tests remain required.

## Local setup
1. Install Python 3.11+ and PostgreSQL.
2. Create DB `my_shope_eazy`.
3. Copy `.env.example` to `.env`; set DB URL, strong SECRET_KEY and payment test credentials.
4. Create and activate virtual environment:
   - Windows: `py -m venv .venv` then `.venv\\Scripts\\activate`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
5. `pip install -r requirements.txt`
6. `python manage.py makemigrations marketplace`
7. `python manage.py migrate`
8. `python manage.py createsuperuser`
9. `python manage.py runserver`

URLs:
- Store: http://127.0.0.1:8000/
- Customer: http://127.0.0.1:8000/account/
- Seller: http://127.0.0.1:8000/seller/
- Admin: http://127.0.0.1:8000/admin/

## Invite-only seller workflow
1. Create a Django staff/superuser.
2. Use POST `/api/admin/invites/` with staff token and JSON `{ "email":"seller@example.com", "expires_days":7 }`.
3. Give the returned invite UUID privately to that seller.
4. Seller submits application at `/seller/` using invite UUID.
5. Admin approves SellerProfile in Django Admin and sets `commission_percent` (e.g. 8.00 or 12.50).
6. Admin approves seller products. Public catalogue only shows approved products from approved sellers.

## API highlights
- GET `/api/products/?q=term`
- POST `/api/auth/register/`, POST `/api/auth/login/`, GET `/api/auth/profile/`, GET `/api/auth/orders/`
- POST `/api/admin/invites/`
- POST `/api/seller/apply/`, GET/POST `/api/seller/dashboard/`, `/api/seller/products/`
- GET/POST/DELETE `/api/cart/`; GET/POST `/api/addresses/`
- POST `/api/checkout/`, POST `/api/payments/verify/`
- GET `/api/orders/<id>/shipment/`; POST same endpoint for staff
- POST `/api/returns/`; POST `/api/admin/orders/<id>/refund/`
- GET `/api/orders/<id>/invoice/`; GET `/api/admin/reports/`

## Payment and compliance notes
Never put Razorpay secret keys in browser JavaScript. Use test keys first. Payment callback signature verification is implemented. Webhook currently verifies and records events; it does not reconcile every event type or update order states. Payment methods available to customers depend on gateway account approval and dashboard configuration.
SellerPayout is a payable ledger, not an actual bank transfer. Implement/approve Razorpay Route linked accounts, KYC and transfer reconciliation before enabling automatic settlements.
Refund endpoint records an admin refund request only; connect the gateway refund API after approval controls, idempotency and reconciliation tests.
Invoice endpoint creates invoice data only, not a compliant GST PDF. Configure seller-of-record, HSN/SAC, place of supply, GST rates, tax breakup and invoice numbering with a qualified Indian tax professional.
SMS needs an approved provider, templates and DLT compliance where applicable. Shipping carrier APIs need merchant credentials and webhook validation.
Cloud hosting blueprint is a starting template. Configure managed PostgreSQL, backups, monitoring, HTTPS, DNS for `myshopeeazy.in`, secrets, email provider, storage and security review before launch.

## Test status
Python syntax is checked at build time. Run migrations, API tests, payment sandbox tests, security tests and full browser acceptance tests in your own configured environment. This project is not certified production-ready.
