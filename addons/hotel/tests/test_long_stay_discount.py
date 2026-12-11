from odoo.tests import tagged

from .common import HotelTestCommon


@tagged('post_install', '-at_install')
class TestLongStayDiscount(HotelTestCommon):

    def test_seven_nights_two_adults(self):
        res = self.create_reservation('2027-01-11', '2027-01-18', adults=2)
        self.assertEqual(res.night_count, 7)
        self.assertEqual(res.room_subtotal, 6205000)
        self.assertEqual(res.discount_amount, 620500)
        self.assertEqual(res.extra_amount, 0)
        self.assertEqual(res.total_amount, 5584500)
        # Baris malam tidak diubah oleh diskon.
        self.assertEqual(sum(res.night_ids.mapped('total_amount')), 6205000)

    def test_seven_nights_three_adults_extra_not_discounted(self):
        res = self.create_reservation('2027-01-11', '2027-01-18', adults=3)
        self.assertEqual(res.discount_amount, 620500)
        self.assertEqual(res.extra_amount, 1400000)
        self.assertEqual(res.total_amount, 6984500)

    def test_six_nights_no_discount(self):
        res = self.create_reservation('2027-01-11', '2027-01-17', adults=2)
        self.assertEqual(res.night_count, 6)
        self.assertEqual(res.discount_amount, 0)
        self.assertEqual(res.total_amount, 5355000)

    def test_five_nights_slide_case_no_discount(self):
        res = self.create_reservation('2027-01-14', '2027-01-19', adults=3)
        self.assertEqual(res.discount_amount, 0)
        self.assertEqual(res.total_amount, 5505000)

    def test_extend_to_seven_nights_gets_discount(self):
        res = self.create_reservation('2027-01-11', '2027-01-17', adults=2)
        self.assertEqual(res.discount_amount, 0)
        res.check_out = '2027-01-18'
        self.assertEqual(res.discount_amount, 620500)
        self.assertEqual(res.total_amount, 5584500)

    def test_discount_rounded_to_nearest_rupiah(self):
        promo = self.RatePlan.create({
            'name': 'Promo', 'room_type_id': self.deluxe.id, 'base_rate': 100005,
        })
        res = self.create_reservation('2027-01-11', '2027-01-18', rate_plan_id=promo.id)
        self.assertEqual(res.room_subtotal, 700035)
        self.assertEqual(res.discount_amount, 70004)  # 70.003,5 -> 70.004
        self.assertEqual(res.total_amount, 630031)
