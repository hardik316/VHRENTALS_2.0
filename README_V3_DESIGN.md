# VH Rentals — V3 Design and Workflow Update

## Design direction
Aurora / Midnight: indigo `#5046E5`, deep navy `#101B38`, turquoise `#089CAE`, pale canvas `#F5F7FD`. WhatsApp stays green for recognition. Shared `VH_rentals/static/VH_rentals/theme.css` applies to public, owner, admin, CRM and property-detail templates.

## Requested changes
- **Explore mobile**: non-sticky header, compact search/intro, two cards per row (including narrow phones). Cards simplify secondary badges and metadata to remain readable. Desktop retains its multi-column layout.
- **Admin and owner add/edit**: the same `owner_add_property.html` template and shared `save_listing` validation service, with role-specific return URLs and permissions. Admin add/edit links now open the unified form rather than the legacy inline editor.
- **Map links**: optional `location_link` on properties. Add/edit form accepts supported HTTPS map URLs; property detail includes Directions and uses the supplied URL for the location card. Includes migration `0011_property_location_link`.
- **Customers/owners CRM**: collapsible record editor, CSV importer, and advanced filters, with results presented first and less form clutter.
- **Owner dashboard and property detail**: shared palette, compact mobile components and revised spacing.

## Upgrade instructions
1. Back up `db.sqlite3` and `media/` before deployment.
2. `pip install -r requirements.txt`
3. `python manage.py migrate` **required** for the new property map link.
4. `python manage.py check`
5. `python manage.py test VH_rentals -v 2`
6. `python manage.py runserver`

## Validation limitations
Python syntax compilation succeeded. SQLite source database was retained. Django is not installed in the build environment, so the Django integration tests and visual browser checks **have not been run**. Verify all role-based workflows on your development machine before deploying. The desktop and mobile designs have been changed in code, but pixel-perfect appearance depends on actual browser rendering and network-loaded CSS/icon assets.

## Notes
The new admin and owner forms use the same template, but the legacy admin inline form markup is still present in `dashboard.html` for compatibility; it is not the primary add/edit entry point. Existing property records will have an empty map URL until edited. Map links are not geocoded; they are direct user-provided links.
