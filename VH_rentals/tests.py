"""Regression tests for public browsing, role access, listing writes and media."""
import json
from decimal import Decimal
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from tempfile import TemporaryDirectory
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from .models import Customer, FavoriteProperty, Owner, Property, PropertyMedia


def valid_listing(**overrides):
    details = {
        'poster_role': 'OWNER',
        'property_name': '2BHK in Science City', 'area': 'Thaltej',
        'location': 'Near Science City Road', 'price': '21000',
        'deposit': '42000', 'brokerage': '1 Month', 'description': 'Two-bedroom rental.',
        'type': 'SEMI', 'building_type': 'FLAT', 'parking_type': 'TWO_WHEELER',
        'suitable_for_family': 'on', 'suitable_for_bachelors_boys': 'on',
        'has_fridge': 'on', 'bed_count': '2', 'poster_index': '0',
    }
    details.update(overrides)
    return details


class RentalsRegressionTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls._temp_media = TemporaryDirectory()
        cls._media_override = override_settings(MEDIA_ROOT=cls._temp_media.name)
        cls._media_override.enable()
        try:
            super().setUpClass()
        except Exception:
            cls._media_override.disable()
            cls._temp_media.cleanup()
            raise

    @classmethod
    def tearDownClass(cls):
        try:
            super().tearDownClass()
        finally:
            cls._media_override.disable()
            cls._temp_media.cleanup()

    @classmethod
    def setUpTestData(cls):
        cls.customer_user = User.objects.create_user('renter', password='StrongPass!234', first_name='Renter')
        cls.owner_user = User.objects.create_user('landlord', password='StrongPass!234', first_name='Landlord')
        cls.other_user = User.objects.create_user('other_owner', password='StrongPass!234')
        cls.admin = User.objects.create_superuser('administrator', 'admin@example.com', 'StrongPass!234')
        cls.prop = Property.objects.create(
            property_name='1BHK in Ghatlodia', area='Ghatlodia', location='Naranpura',
            price=Decimal('20000'), deposit=Decimal('20000'), brokerage='20000',
            type='FULL', building_type='FLAT', description='Near main road',
            posted_by=cls.owner_user,
        )
        cls.owner_profile = Owner.objects.create(user=cls.owner_user, name='Landlord', phone='9000011111')
        cls.owner_profile.properties.add(cls.prop)

    def test_public_browse_and_detail_requires_login(self):
        index = self.client.get(reverse('home'))
        self.assertEqual(index.status_code, 200)
        self.assertContains(index, 'Find your next place')
        self.assertContains(index, '1BHK in Ghatlodia')
        anon_details = self.client.get(reverse('property_detail', args=[self.prop.pk]))
        self.assertEqual(anon_details.status_code, 302)
        self.client.force_login(self.customer_user)
        details = self.client.get(reverse('property_detail', args=[self.prop.pk]))
        self.assertEqual(details.status_code, 200)
        self.assertContains(details, 'Naranpura')
        self.assertContains(details, '₹20000')

    def test_role_permissions(self):
        self.assertEqual(self.client.get(reverse('admin_dashboard')).status_code, 302)
        self.client.force_login(self.customer_user)
        self.assertEqual(self.client.get(reverse('owner_index')).status_code, 200)
        self.assertEqual(self.client.get(reverse('admin_dashboard')).status_code, 302)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('admin_dashboard')).status_code, 200)
        self.assertContains(self.client.get(reverse('admin_dashboard')), 'Total listings')

    def test_owner_create_pending_until_admin_approval(self):
        self.client.force_login(self.owner_user)
        response = self.client.post(reverse('owner_save_property'), valid_listing())
        self.assertEqual(response.status_code, 200, response.content)
        pk = response.json()['property_id']
        new = Property.objects.get(pk=pk)
        self.assertEqual(new.posted_by_id, self.owner_user.pk)
        self.assertEqual(new.price, Decimal('21000.00'))
        self.assertTrue(new.has_fridge)
        self.assertTrue(new.owners.filter(user=self.owner_user).exists())
        self.assertContains(self.client.get(reverse('owner_index')), '2BHK in Science City')
        self.assertEqual(new.review_status, 'PENDING')
        self.assertNotContains(self.client.get(reverse('home')), '2BHK in Science City')
        self.client.logout()
        self.assertEqual(self.client.get(reverse('property_detail', args=[pk])).status_code, 302)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse('review_property', args=[pk]), {'action': 'APPROVED'}).status_code, 302)
        self.assertContains(self.client.get(reverse('home')), '2BHK in Science City')

    def test_owner_edit_does_not_change_admin_or_others(self):
        self.client.force_login(self.other_user)
        response = self.client.post(reverse('owner_save_property'), valid_listing(property_id=str(self.prop.pk)))
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.client.get(reverse('owner_edit_property', args=[self.prop.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('owner_delete_property', args=[self.prop.pk])).status_code, 404)
        self.client.force_login(self.owner_user)
        response = self.client.post(reverse('owner_save_property'), valid_listing(property_id=str(self.prop.pk), price='22500'))
        self.assertEqual(response.status_code, 200, response.content)
        self.prop.refresh_from_db()
        self.assertEqual(self.prop.price, Decimal('22500.00'))

    def test_shared_validation_invalid_values_cannot_save(self):
        self.client.force_login(self.owner_user)
        for values in [
            {'price': '-100'}, {'price': 'not-a-price'}, {'deposit': '-4'},
            {'bed_count': '-1'}, {'bed_count': '200'},
            {'building_type': 'NOT_A_TYPE'}, {'property_name': ''},
            {'poster_role': ''}, {'description': ''},
            {'suitable_for_family': '', 'suitable_for_bachelors_boys': ''},
        ]:
            with self.subTest(values=values):
                response = self.client.post(reverse('owner_save_property'), valid_listing(**values))
                self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(Property.objects.count(), 1)

    def test_admin_uses_same_write_validation(self):
        self.client.force_login(self.admin)
        bad = self.client.post(reverse('save_property'), valid_listing(price='-8'))
        self.assertEqual(bad.status_code, 400)
        response = self.client.post(reverse('save_property'), valid_listing(property_name='Admin Added Flat'))
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(Property.objects.get(pk=response.json()['property_id']).property_name, 'Admin Added Flat')

    def test_admin_assigned_owner_can_edit_property(self):
        prop = Property.objects.create(property_name='Admin flat', area='Ahmedabad', location='Main Street',
            price=12000, deposit=12000, brokerage='0', type='SEMI', description='Rental from administrator')
        self.owner_profile.properties.add(prop)
        self.client.force_login(self.owner_user)
        self.assertEqual(self.client.get(reverse('owner_edit_property', args=[prop.pk])).status_code, 200)
        result = self.client.post(reverse('owner_save_property'), valid_listing(property_id=prop.pk))
        self.assertEqual(result.status_code, 200, result.content)

    def test_admin_can_explicitly_link_crm_owner_to_registered_account(self):
        crm = Owner.objects.create(name='Managed CRM owner', phone='9000088888')
        crm.properties.add(self.prop)
        self.client.force_login(self.admin)
        response = self.client.post(reverse('owner_dashboard'), {
            'owner_id': crm.pk, 'name': crm.name, 'phone': crm.phone,
            'linked_user': self.other_user.pk, 'properties': [self.prop.pk],
        })
        self.assertEqual(response.status_code, 302)
        crm.refresh_from_db()
        self.assertEqual(crm.user_id, self.other_user.pk)
        self.client.force_login(self.other_user)
        self.assertContains(self.client.get(reverse('owner_index')), '1BHK in Ghatlodia')

    def test_favorites_cross_pages(self):
        self.assertEqual(self.client.post(reverse('toggle_favorite'), content_type='application/json',
            data=json.dumps({'property_id': self.prop.pk})).status_code, 401)
        self.client.force_login(self.customer_user)
        resp = self.client.post(reverse('toggle_favorite'), content_type='application/json',
            data=json.dumps({'property_id': self.prop.pk}))
        self.assertEqual(resp.json()['status'], 'added')
        self.assertContains(self.client.get(reverse('property_detail', args=[self.prop.pk])), 'Saved')
        self.assertTrue(FavoriteProperty.objects.filter(user=self.customer_user, property=self.prop).exists())
        self.assertEqual(self.client.post(reverse('toggle_favorite'), content_type='application/json',
            data=json.dumps({'property_id': self.prop.pk})).json()['status'], 'removed')

    def test_write_endpoints_enforce_post(self):
        self.client.force_login(self.admin)
        for url in [reverse('save_property'), reverse('generate_reel', args=[self.prop.pk]),
                    reverse('delete_property', args=[self.prop.pk]), reverse('api_logout')]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 405)

    def test_csrf_protected_requests(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner_user)
        no_token = client.post(reverse('owner_save_property'), valid_listing())
        self.assertEqual(no_token.status_code, 403)
        client.get(reverse('owner_add_property'))
        csrf = client.cookies['csrftoken'].value
        with_token = client.post(reverse('owner_save_property'), valid_listing(), HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(with_token.status_code, 200, with_token.content)

    def test_registration_does_not_claim_unverified_crm_record(self):
        Customer.objects.create(name='Existing CRM', phone='9000099999', customer_detail='Private note')
        response = self.client.post(reverse('api_register'),
            content_type='application/json', data=json.dumps({
                'username':'freshuser','password':'StrongPass!234','phone':'9000099999',
            }))
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(Customer.objects.filter(phone='9000099999').count(), 2)
        original = Customer.objects.get(name='Existing CRM')
        self.assertIsNone(original.user)
        self.assertEqual(original.customer_detail, 'Private note')

    def test_rejects_bad_json_and_media(self):
        self.assertEqual(self.client.post(reverse('api_login'), data='{broken', content_type='application/json').status_code, 400)
        self.client.force_login(self.owner_user)
        bad = SimpleUploadedFile('evil.svg', b'<svg onload="alert(1)"/>', content_type='image/svg+xml')
        response = self.client.post(reverse('owner_save_property'), {**valid_listing(), 'files': bad})
        self.assertEqual(response.status_code, 400)

    def test_media_cover_and_reel_status(self):
        self.client.force_login(self.owner_user)
        uploaded = SimpleUploadedFile('home.jpg', b'fake-jpg-for-upload-policy-test', content_type='image/jpeg')
        response = self.client.post(reverse('owner_save_property'), {**valid_listing(), 'files': uploaded})
        self.assertEqual(response.status_code, 200, response.content)
        prop = Property.objects.get(pk=response.json()['property_id'])
        self.assertEqual(prop.reel_status, 'NOT_GENERATED')
        self.assertTrue(prop.media.first().is_poster)
        response = self.client.post(reverse('owner_delete_media', args=[prop.media.first().id]))
        self.assertEqual(response.status_code, 200)
        prop.refresh_from_db()
        self.assertEqual(prop.reel_status, 'NO_MEDIA')


class MapLinkAndUnifiedFormTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser('mapadmin', 'mapadmin@example.com', 'StrongPass!234')
        self.owner = User.objects.create_user('mapowner', password='StrongPass!234')

    def test_admin_owner_use_same_property_form(self):
        self.client.force_login(self.admin)
        admin_form = self.client.get(reverse('admin_add_property'))
        self.assertEqual(admin_form.status_code, 200)
        self.assertContains(admin_form, 'name="location_link"')
        self.client.force_login(self.owner)
        owner_form = self.client.get(reverse('owner_add_property'))
        self.assertEqual(owner_form.status_code, 200)
        self.assertContains(owner_form, 'name="location_link"')

    def test_map_link_is_saved_and_visible_to_renters(self):
        self.client.force_login(self.owner)
        url = 'https://maps.app.goo.gl/ExampleListing'
        response = self.client.post(reverse('owner_save_property'), valid_listing(location_link=url))
        self.assertEqual(response.status_code, 200)
        listing = Property.objects.get(property_name='2BHK in Science City')
        self.assertEqual(listing.location_link, url)
        self.client.logout()
        self.assertEqual(self.client.get(reverse('property_detail', args=[listing.pk])).status_code, 302)
        listing.review_status = 'APPROVED'
        listing.save(update_fields=['review_status'])
        renter = User.objects.create_user('maprenter', password='StrongPass!234')
        self.client.force_login(renter)
        self.assertContains(self.client.get(reverse('property_detail', args=[listing.pk])), url)

    def test_external_or_insecure_map_link_rejected(self):
        self.client.force_login(self.owner)
        for bad_url in ('http://maps.google.com/example', 'https://maps.google.com.evil.com/',
                        'javascript:alert(1)', 'https://example.com'):
            response = self.client.post(reverse('owner_save_property'), valid_listing(location_link=bad_url))
            self.assertEqual(response.status_code, 400)
        self.assertFalse(Property.objects.filter(property_name='2BHK in Science City').exists())


class ApprovalWorkflowTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser('approvaladmin', 'approval@example.com', 'StrongPass!234')
        self.owner = User.objects.create_user('approvalowner', password='StrongPass!234')

    def test_owner_record_created_only_after_successful_listing(self):
        self.client.force_login(self.owner)
        self.client.get(reverse('owner_index'))
        self.client.get(reverse('owner_add_property'))
        self.assertFalse(Owner.objects.filter(user=self.owner).exists())
        self.assertEqual(self.client.post(reverse('owner_save_property'), {}).status_code, 400)
        self.assertFalse(Owner.objects.filter(user=self.owner).exists())
        response = self.client.post(reverse('owner_save_property'), valid_listing())
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Owner.objects.filter(user=self.owner).exists())

    def test_review_is_admin_only_and_rejection_stays_private(self):
        self.client.force_login(self.owner)
        pk = self.client.post(reverse('owner_save_property'), valid_listing()) .json()['property_id']
        self.assertEqual(self.client.post(reverse('review_property', args=[pk]), {'action': 'APPROVED'}).status_code, 302)
        self.assertEqual(Property.objects.get(pk=pk).review_status, 'PENDING')
        self.client.force_login(self.admin)
        self.client.post(reverse('review_property', args=[pk]), {'action': 'REJECTED'})
        self.assertEqual(self.client.get(reverse('property_detail', args=[pk])).status_code, 404)
        self.assertEqual(Property.objects.get(pk=pk).review_status, 'REJECTED')

    def test_agent_page_is_available(self):
        self.assertContains(self.client.get(reverse('vh_agent')), 'Coming soon')


class CRMAndActiveToggleTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser('crmadmin', 'crm@example.com', 'StrongPass!234')
        self.prop = Property.objects.create(
            property_name='2BHK Orchid', project_name='Goyal Orchid', area='Thaltej',
            location='Science City Road', price=Decimal('24000'), deposit=Decimal('48000'),
            brokerage='0', type='FULL', building_type='FLAT', description='Spacious flat',
        )

    def test_toggle_property_active_hides_from_public(self):
        self.assertContains(self.client.get(reverse('home')), '2BHK Orchid')
        self.client.force_login(self.admin)
        res = self.client.post(reverse('toggle_property_active', args=[self.prop.pk]))
        self.assertEqual(res.status_code, 200)
        self.assertFalse(res.json()['is_active'])
        self.assertNotContains(self.client.get(reverse('home')), '2BHK Orchid')

    def test_add_area_and_customer_crm_fields(self):
        self.client.force_login(self.admin)
        area_res = self.client.post(reverse('add_area'), json.dumps({'name': 'Prahlad Nagar'}), content_type='application/json')
        self.assertEqual(area_res.status_code, 200)
        self.assertEqual(area_res.json()['name'], 'Prahlad Nagar')

        cust_res = self.client.post(reverse('customer_dashboard'), {
            'phone': '+91 987654321099',
            'name': 'Kiran Patel',
            'area': 'Prahlad Nagar',
            'bhk': '2.5',
            'budget': '20-25 k',
            'source': 'INSTA',
            'liked_properties': [self.prop.pk],
        })
        self.assertEqual(cust_res.status_code, 302)
        c = Customer.objects.get(name='Kiran Patel')
        self.assertEqual(c.phone, '+91 987654321099')
        self.assertEqual(c.bhk, '2.5')
        self.assertEqual(c.source, 'INSTA')
        self.assertTrue(c.liked_properties.filter(pk=self.prop.pk).exists())

    def test_owner_crm_numeric_phone_and_link(self):
        self.client.force_login(self.admin)
        res = self.client.post(reverse('owner_dashboard'), {
            'phone': '919988776655',
            'name': 'Ramesh Bhai',
            'address': 'Plot 12, Thaltej',
            'project_name': 'Goyal Orchid',
            'description': 'Direct owner',
            'properties': [self.prop.pk],
        })
        self.assertEqual(res.status_code, 302)
        o = Owner.objects.get(name='Ramesh Bhai')
        self.assertEqual(o.phone, '919988776655')
        self.assertTrue(o.properties.filter(pk=self.prop.pk).exists())


class VH3RefinementTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls._temp_media = TemporaryDirectory()
        cls._media_override = override_settings(MEDIA_ROOT=cls._temp_media.name)
        cls._media_override.enable()
        try:
            super().setUpClass()
        except Exception:
            cls._media_override.disable()
            cls._temp_media.cleanup()
            raise

    @classmethod
    def tearDownClass(cls):
        try:
            super().tearDownClass()
        finally:
            cls._media_override.disable()
            cls._temp_media.cleanup()

    def setUp(self):
        self.admin = User.objects.create_superuser('vh3admin', 'vh3@example.com', 'StrongPass!234')
        self.renter = User.objects.create_user('vh3renter', password='StrongPass!234')

    def test_favorite_photo_separate_from_gallery_and_og_preview(self):
        self.client.force_login(self.admin)
        gallery_img = SimpleUploadedFile('gallery.jpg', b'gallery-bytes', content_type='image/jpeg')
        fav_img = SimpleUploadedFile('promo_fav.jpg', b'fav-bytes', content_type='image/jpeg')
        res = self.client.post(reverse('save_property'), {
            **valid_listing(property_name='3BHK Luxury', ac_count='2', has_gas_line='on', has_wifi='on', property_floor='4', parking_type='BOTH'),
            'files': gallery_img,
            'favorite_photo': fav_img,
        })
        self.assertEqual(res.status_code, 200, res.content)
        prop = Property.objects.get(pk=res.json()['property_id'])
        self.assertEqual(prop.media.count(), 1)
        self.assertTrue(bool(prop.favorite_photo))
        self.assertIn('promo_fav', prop.get_share_photo_url())
        self.assertEqual(prop.get_amenity_count(), 5)

        # Public preview exposes OG image (favorite photo) without login
        self.client.logout()
        prev = self.client.get(reverse('property_preview', args=[prop.pk]))
        self.assertEqual(prev.status_code, 200)
        self.assertContains(prev, 'promo_fav')
        self.assertContains(prev, 'og:image')

        # Detail page requires login and shows Amenities (3) without Floor/Parking in amenities
        self.client.force_login(self.renter)
        detail = self.client.get(reverse('property_detail', args=[prop.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, 'Amenities (5)')

        # Removing favorite photo preserves gallery
        self.client.force_login(self.admin)
        res2 = self.client.post(reverse('save_property'), {
            **valid_listing(property_id=str(prop.pk), property_name='3BHK Luxury', remove_favorite_photo='1'),
        })
        self.assertEqual(res2.status_code, 200)
        prop.refresh_from_db()
        self.assertFalse(bool(prop.favorite_photo))
        self.assertEqual(prop.media.count(), 1)

    def test_customer_m2m_areas_and_multi_bhk(self):
        self.client.force_login(self.admin)
        res = self.client.post(reverse('customer_dashboard'), {
            'phone': '+91 9988776655',
            'name': 'Multi Area User',
            'area_names': ['Ghatlodiya', 'Satellite'],
            'bhk': ['2', '2.5'],
            'furnishing_type': 'KITCHEN_FIXED',
        })
        self.assertEqual(res.status_code, 302)
        c = Customer.objects.get(name='Multi Area User')
        self.assertEqual(list(c.areas.order_by('name').values_list('name', flat=True)), ['Ghatlodiya', 'Satellite'])
        self.assertEqual(c.get_bhk_labels(), '2 BHK, 2.5 BHK')
        self.assertEqual(c.get_furnishing_type_display(), 'Kitchen Fixed')
        filtered = self.client.get(reverse('customer_dashboard'), {'bhk': '2.5', 'area': 'Satellite'})
        self.assertContains(filtered, 'Multi Area User')

    def test_area_search_endpoint(self):
        from .models import Area
        Area.objects.get_or_create(name='Ghatlodia')
        Area.objects.get_or_create(name='Satellite')
        self.client.force_login(self.admin)
        res = self.client.get(reverse('search_areas'), {'q': 'gha'})
        self.assertEqual(res.status_code, 200)
        names = [r['name'] for r in res.json()['results']]
        self.assertIn('Ghatlodia', names)
        self.assertNotIn('Satellite', names)
