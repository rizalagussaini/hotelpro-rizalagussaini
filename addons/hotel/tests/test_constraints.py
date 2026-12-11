from psycopg2 import IntegrityError

from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import HotelTestCommon


@tagged('post_install', '-at_install')
class TestReservationConstraints(HotelTestCommon):

    # --- tanggal & tamu ---
    def test_checkout_equal_checkin_rejected(self):
        with self.assertRaisesRegex(ValidationError, 'minimal 1 malam'):
            self.create_reservation('2027-01-14', '2027-01-14')

    def test_checkout_before_checkin_rejected(self):
        with self.assertRaises(ValidationError):
            self.create_reservation('2027-01-14', '2027-01-12')

    def test_five_adults_in_deluxe_rejected(self):
        with self.assertRaisesRegex(ValidationError, 'maks 4'):
            self.create_reservation('2027-01-14', '2027-01-15', adults=5)

    def test_children_count_toward_max_capacity(self):
        with self.assertRaises(ValidationError):
            self.create_reservation('2027-01-14', '2027-01-15', adults=3, children=2)

    def test_zero_adults_rejected(self):
        with self.assertRaisesRegex(ValidationError, 'dewasa minimal 1'):
            self.create_reservation('2027-01-14', '2027-01-15', adults=0, children=1)

    # --- kecocokan tipe kamar ---
    def test_superior_room_on_deluxe_rejected(self):
        with self.assertRaises(ValidationError):
            self.create_reservation('2027-01-14', '2027-01-15', room_id=self.room_superior.id)

    def test_superior_rate_plan_on_deluxe_rejected(self):
        with self.assertRaises(ValidationError):
            self.create_reservation('2027-01-14', '2027-01-15',
                                    rate_plan_id=self.superior_plan.id)

    # --- rate plan default ---
    def test_default_rate_plan_filled_automatically(self):
        res = self.create_reservation('2027-01-14', '2027-01-15')
        self.assertEqual(res.rate_plan_id, self.plan)

    def test_only_one_default_per_room_type(self):
        with self.assertRaisesRegex(ValidationError, 'Hanya boleh ada 1 rate plan default'):
            self.RatePlan.create({
                'name': 'Deluxe Lain', 'room_type_id': self.deluxe.id, 'is_default': True,
            })
        second = self.RatePlan.create({'name': 'Deluxe Lain', 'room_type_id': self.deluxe.id})
        with self.assertRaises(ValidationError):
            second.is_default = True

    def test_default_per_room_type_is_independent(self):
        suite = self.env['hotel.room.type'].create({
            'name': 'Suite', 'code': 'TSTE', 'base_capacity': 2, 'max_capacity': 4,
            'base_rate': 2000000,
        })
        plan = self.RatePlan.create({'name': 'Suite RO', 'room_type_id': suite.id, 'is_default': True})
        self.assertEqual(suite._get_default_rate_plan(), plan)
        self.assertEqual(plan.base_rate, 2000000)

    def test_room_type_without_default_plan_rejected(self):
        bare = self.env['hotel.room.type'].create({
            'name': 'Tanpa Plan', 'code': 'TNOP', 'base_capacity': 1, 'max_capacity': 2,
        })
        with self.assertRaisesRegex(ValidationError, 'Rate plan wajib diisi'):
            self.create_reservation('2027-01-14', '2027-01-15', room_type_id=bare.id)

    # --- musim & override ---
    def test_season_end_before_start_rejected(self):
        with self.assertRaises(ValidationError):
            self.Season.create({
                'rate_plan_id': self.plan.id, 'name': 'Salah',
                'date_start': '2027-02-10', 'date_end': '2027-02-01', 'percent': 10,
            })

    def test_override_unique_per_plan_and_date(self):
        self.Override.create({'rate_plan_id': self.plan.id, 'date': '2027-03-01', 'rate': 1})
        with mute_logger('odoo.sql_db'), self.assertRaises(IntegrityError):
            self.Override.create({'rate_plan_id': self.plan.id, 'date': '2027-03-01', 'rate': 2})
            self.env.flush_all()

    # --- malam sudah ditagih ---
    def _billed_reservation(self):
        res = self.create_reservation('2027-01-13', '2027-01-16')
        res.night_ids[0].is_billed = True
        return res

    def test_billed_night_cannot_be_deleted(self):
        res = self._billed_reservation()
        with self.assertRaisesRegex(UserError, 'sudah ditagih'):
            res.night_ids[0].unlink()

    def test_reservation_with_billed_night_cannot_be_deleted(self):
        res = self._billed_reservation()
        with self.assertRaisesRegex(UserError, 'sudah ditagih'):
            res.unlink()

    def test_unbilled_reservation_can_be_deleted(self):
        res = self.create_reservation('2027-01-13', '2027-01-16')
        res.unlink()
        self.assertFalse(res.exists())

    def test_change_rate_plan_with_billed_night_rejected(self):
        res = self._billed_reservation()
        other = self.RatePlan.create({'name': 'Deluxe Promo', 'room_type_id': self.deluxe.id})
        with self.assertRaisesRegex(UserError, 'sudah ditagih'):
            res.rate_plan_id = other

    def test_change_room_type_with_billed_night_rejected(self):
        res = self._billed_reservation()
        with self.assertRaises(UserError):
            res.room_type_id = self.superior

    def test_change_dates_with_billed_night_rejected(self):
        res = self._billed_reservation()
        with self.assertRaises(UserError):
            res.check_out = '2027-01-18'
        with self.assertRaises(UserError):
            res.check_in = '2027-01-14'

    def test_sync_nights_never_deletes_billed_night(self):
        res = self._billed_reservation()
        # Paksa rentang tanggal tanpa lewat write() untuk menguji _sync_nights langsung.
        self.env.cr.execute(
            "UPDATE hotel_reservation SET check_in = '2027-01-14' WHERE id = %s", [res.id])
        self.env.invalidate_all()
        with self.assertRaisesRegex(UserError, 'sudah ditagih'):
            res._sync_nights()

    def test_unchanged_value_write_allowed_with_billed_night(self):
        res = self._billed_reservation()
        res.write({'rate_plan_id': res.rate_plan_id.id, 'check_in': '2027-01-13'})
        self.assertEqual(len(res.night_ids), 3)

    def test_change_dates_after_checkout_rejected(self):
        res = self.create_reservation('2027-01-13', '2027-01-15', room_id=self.room_deluxe.id)
        res.action_confirm()
        res.action_check_in()
        res.action_check_out()
        with self.assertRaisesRegex(UserError, 'Check-out'):
            res.check_out = '2027-01-16'
