from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import HotelTestCommon


@tagged('post_install', '-at_install')
class TestReservationState(HotelTestCommon):

    def setUp(self):
        super().setUp()
        self.res = self.create_reservation('2027-01-14', '2027-01-16')

    def test_new_reservation_is_pending(self):
        self.assertEqual(self.res.state, 'pending')
        self.assertTrue(self.res.name.startswith('RSV/'))

    def test_direct_state_write_rejected(self):
        with self.assertRaisesRegex(UserError, 'tidak boleh diubah langsung'):
            self.res.write({'state': 'confirmed'})
        with self.assertRaises(UserError):
            self.res.write({'state': 'checked_in'})
        self.assertEqual(self.res.state, 'pending')

    def test_create_with_other_state_rejected(self):
        with self.assertRaises(UserError):
            self.create_reservation('2027-01-20', '2027-01-21', state='checked_in')

    def test_checkin_from_pending_rejected(self):
        self.res.room_id = self.room_deluxe
        with self.assertRaisesRegex(UserError, 'Tidak bisa check-in .* statusnya Pending'):
            self.res.action_check_in()

    def test_checkin_without_room_rejected(self):
        self.res.action_confirm()
        with self.assertRaisesRegex(UserError, 'belum punya kamar fisik'):
            self.res.action_check_in()

    def test_full_flow_and_room_status(self):
        self.res.action_confirm()
        self.assertEqual(self.res.state, 'confirmed')
        self.res.room_id = self.room_deluxe
        self.res.action_check_in()
        self.assertEqual(self.res.state, 'checked_in')
        self.assertEqual(self.room_deluxe.state, 'occupied')
        self.res.action_check_out()
        self.assertEqual(self.res.state, 'checked_out')
        self.assertEqual(self.room_deluxe.state, 'available')
        self.assertEqual(self.room_deluxe.housekeeping_state, 'dirty')

    def test_cancel_and_no_show(self):
        self.res.action_cancel()
        self.assertEqual(self.res.state, 'cancelled')
        other = self.create_reservation('2027-01-20', '2027-01-21')
        other.action_confirm()
        other.action_no_show()
        self.assertEqual(other.state, 'no_show')

    def test_forbidden_transitions(self):
        with self.assertRaises(UserError):
            self.res.action_check_out()  # Pending -> Check-out
        self.res.action_confirm()
        with self.assertRaises(UserError):
            self.res.action_confirm()  # Confirmed -> Confirmed
        self.res.room_id = self.room_deluxe
        self.res.action_check_in()
        with self.assertRaises(UserError):
            self.res.action_cancel()  # Check-in -> Dibatalkan
        with self.assertRaises(UserError):
            self.res.action_no_show()
        self.res.action_check_out()
        with self.assertRaises(UserError):
            self.res.action_check_in()  # Check-out -> Check-in

    def test_cancelled_cannot_check_in(self):
        self.res.room_id = self.room_deluxe
        self.res.action_cancel()
        with self.assertRaisesRegex(UserError, 'Dibatalkan'):
            self.res.action_check_in()
