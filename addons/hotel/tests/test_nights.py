from datetime import date, timedelta

from odoo.tests import tagged

from .common import HotelTestCommon


@tagged('post_install', '-at_install')
class TestReservationNights(HotelTestCommon):

    def test_thursday_to_monday_five_nights(self):
        """Studi kasus slide: Kam 14 - Sen 19 Jan 2027, 3 dewasa = 5.505.000."""
        res = self.create_reservation('2027-01-14', '2027-01-19', adults=3)
        self.assertEqual(res.night_count, 5)
        self.assertEqual(len(res.night_ids), 5)
        self.assertEqual(res.night_ids.mapped('date'),
                         [date(2027, 1, 14) + timedelta(days=i) for i in range(5)])
        self.assertEqual(res.night_ids.mapped('rate'),
                         [850000, 977500, 977500, 850000, 850000])
        self.assertEqual(res.room_subtotal, 4505000)
        self.assertEqual(res.extra_amount, 1000000)
        self.assertEqual(res.discount_amount, 0)
        self.assertEqual(res.total_amount, 5505000)

    def test_friday_to_sunday_two_weekend_nights(self):
        res = self.create_reservation('2027-01-15', '2027-01-17', adults=2)
        self.assertEqual(len(res.night_ids), 2)
        self.assertEqual(res.night_ids.mapped('rate'), [977500, 977500])
        self.assertEqual(res.total_amount, 1955000)

    def test_children_counted_but_not_charged(self):
        res = self.create_reservation('2027-01-13', '2027-01-14', adults=2, children=2)
        self.assertEqual(res.extra_amount, 0)
        self.assertEqual(res.total_amount, 850000)

    def test_extend_keeps_existing_nights(self):
        res = self.create_reservation('2027-01-13', '2027-01-15')
        old_nights = res.night_ids
        res.check_out = '2027-01-17'
        self.assertEqual(len(res.night_ids), 4)
        self.assertTrue(old_nights <= res.night_ids)

    def test_shorten_removes_nights(self):
        res = self.create_reservation('2027-01-13', '2027-01-17')
        res.check_out = '2027-01-15'
        self.assertEqual(res.night_ids.mapped('date'), [date(2027, 1, 13), date(2027, 1, 14)])
        self.assertEqual(res.night_count, 2)
