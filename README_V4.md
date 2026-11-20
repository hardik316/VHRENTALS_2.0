# VH Rentals V4 — Pearl & Teal

## Features
- Light-first Pearl / Teal design; compact two-column mobile listings. Search header scrolls away.
- VH Agent coming-soon page replaces quick property-category strip.
- Public listing chatbot (index and property detail) searches approved listings and provides support call / WhatsApp contact. This is a deterministic keyword matcher, not an AI model.
- Owner listings start PENDING, appear in owner dashboard, and are excluded from public listing and public details until admin approves.
- Admin review buttons in Property Listings approve or reject submissions. Owner edits return listings to PENDING.
- Existing properties are migrated as APPROVED to preserve current public listings.
- Owner CRM record created only after a successful property submission, not by visiting owner pages.
- Property-detail gallery uses contain instead of cover and a pale backdrop to preserve full images.

## Install and validate
Run `pip install -r requirements.txt`, `python manage.py migrate`, `python manage.py check`, `python manage.py test VH_rentals -v 2`, and `python manage.py runserver`.

Back up db.sqlite3 and media before migration. Test with separate admin, owner and customer accounts before deploying. Django integration tests and browser rendering were not executable in this environment; syntax and ZIP integrity checks were performed.

## Notes
- Owner submissions are private until an admin reviews them. The owner can preview their own pending listing.
- This ZIP contains the existing development SQLite database. Do not deploy it as-is to production.
- The chatbot is available on Explore and Property Detail; it does not run on admin screens.
