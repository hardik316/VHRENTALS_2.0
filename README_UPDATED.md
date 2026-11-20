# VH Rentals — Modern App Update

## What's included

The **original Django app, database and property media are preserved**. This version adds a cohesive responsive white/navy/royal-blue theme to the public Explore page, property detail page, customer profile, owner listing/add-edit pages, and admin listing/customer/owner pages.

- **Explore:** quick building-category chips with real record counts, clearer page hierarchy, responsive listing cards, deposit metadata, working favorites/search/sort/filter integration, less ambiguous BHK extraction, and HTML-safe card output.
- **Property detail:** public browsing without forced sign-in, existing photo carousel/lightbox and amenities, saved/share/WhatsApp actions, consistent contact configuration, modern style.
- **Owner/agent:** guided add/edit sections, shared validation with admin, required role choice, media uploads, listing ownership checks, and a consistent mobile layout.
- **Admin:** at-a-glance properties/media/customers/owners counts, matching listing validation, safer save/error handling, admin-only actions and reel POST requests.
- **Data sync:** a single `save_listing` service for owner/admin listing writes, owner-linked listing assignment, poster-first media ordering, cover fallback after deletion, status reset on media updates, and existing customer/owner CRM references retained.
- **Security and reliability:** CSRF protection restored for JSON/form endpoints, POST-only mutations including logout and reel operations, server-side field/media validation, malformed-JSON handling, stronger registration passwords, avoidance of automatic account claims based solely on an unverified phone, and environment-based settings.

## Start the project (Windows)

```powershell
cd VHRENTALS
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Visit `http://127.0.0.1:8000/` for Explore, `/owner/` for owner listings, and `/admn/` for the superuser admin portal.

On Linux/macOS replace the virtualenv commands with `python3 -m venv .venv` and `source .venv/bin/activate`.

**Do not run `flush` or delete `db.sqlite3`.** The ZIP contains your original data (7 property listings plus their media). Make a separate backup of the database and `media/` before deploying or updating an existing server.

## Configuration

The site reads environment variables directly. `.env.example` is a guide and is **not loaded automatically** by Django. Set them in your shell or hosting control panel. `VH_CONTACT_PHONE` is the shared public contact number shown in call/WhatsApp/reel information; change it to your real operational number if needed.

For a production environment use:

```text
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=<random strong server-only key>
DJANGO_ALLOWED_HOSTS=your.domain.example
DJANGO_CSRF_TRUSTED_ORIGINS=https://your.domain.example
VH_CONTACT_PHONE=<your real 10-digit business phone>
```

Configure static/media hosting, HTTPS, an appropriate WSGI server, and process/job supervision before production. The UI still loads Tailwind's CDN runtime and Font Awesome/Google fonts from third-party CDNs. For a fully self-hosted production build, compile Tailwind and host its output locally. Reels need FFmpeg/moviepy and a properly managed worker; on-demand subprocess generation has not been end-to-end verified in this environment.

## Testing

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test VH_rentals -v 2
```

The added regression suite covers role permissions, owner and admin saves, cross-page visibility, tenant/price validation, owner assignment/edit ownership, favorites, CSRF, POST-only operations, media deletes, and CRM/registration isolation.

**Test status for this delivery:** the uploaded SQLite database passed `PRAGMA integrity_check`, Python compiled successfully, and client-side JavaScript parsing was checked with Node.js after neutralizing server-side template expressions. Django itself was unavailable in the provided execution environment and could not be installed due to blocked package downloads. Therefore **Django tests, migrations, live requests, and browser interaction tests were authored or reviewed, but not executed**. Run the above commands locally before production use.

## Workflow notes and known limits

- The admin property editor and owner add-property form have different presentations but use the **same backend validation**. New admin listings default to allowing all tenant groups; the admin may edit this selection.
- Owner-visible listings are those posted by their user account **or explicitly assigned to their Owner profile** via the admin Owner CRM. Accounts are **not** automatically linked to unverified CRM phone numbers.
- Customers are users browsing/saving properties. Their saved properties sync through the existing `FavoriteProperty` model. A separate inquiry tracking feature is not present in the source app, so it has **not** been fabricated.
- Property detail pages are publicly viewable; saving favorites, managing listings, and user profile data still require login.
- Uploaded media limit: 30 files/listing, 30 MB/file; JPG/JPEG/PNG/WebP/GIF/AVIF and MP4/WebM/MOV. Reel generation currently only accepts non-video properties with at least one JPG/PNG/WebP image.
- There is no real property verification process in the source code; this update **does not show misleading “verified” badges or “no brokerage” guarantees**.
- Imported contacts are treated as CRM records; they are not proof of account ownership and should not be merged with login accounts without phone verification.

## Key files

- `VH_rentals/services.py` — shared property write + validation service
- `VH_rentals/views.py` — role-aware views and endpoints
- `VH_rentals/static/VH_rentals/theme.css` — responsive visual design system
- `VH_rentals/templates/` — updated customer/admin/owner pages
- `VH_rentals/tests.py` — regression suite
- `VH_rentals/migrations/0010_propertymedia_ordering.py` — cover-photo ordering metadata
- `vhrentals/settings.py` — environment-based settings

### Linking an existing owner record to an account

In **Admin → Owners**, edit the CRM owner, select a registered account under **Link to registered account**, and select the properties to assign. This explicit administrative link makes the assigned properties visible at `/owner/` for that user. If the user already has a different Owner profile, edit the existing profile instead; the system prevents double-linking.
