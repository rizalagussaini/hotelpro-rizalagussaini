from datetime import date

from odoo.tests import tagged

from .common import HotelTestCommon


@tagged('post_install', '-at_install')
class TestRateResolution(HotelTestCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.christmas = cls.Season.create({
            'rate_plan_id': cls.plan.id, 'name': 'Natal',
            'date_start': '2026-12-20', 'date_end': '2027-01-05',
            'percent': 40, 'priority': 20,
        })
        cls.override_nye = cls.Override.create({
            'rate_plan_id': cls.plan.id, 'date': '2026-12-31', 'rate': 1700000,
        })

    def test_weekday_uses_base_rate(self):
        res = self.create_reservation('2027-01-13', '2027-01-14')
        self.assertEqual(res.night_ids.rate, 850000)

    def test_christmas_beats_weekend(self):
        self.assertEqual(date(2026, 12, 25).weekday(), 4)  # Jumat
        res = self.create_reservation('2026-12-25', '2026-12-26')
        self.assertEqual(res.night_ids.rate, 1190000)

    def test_override_beats_christmas(self):
        res = self.create_reservation('2026-12-31', '2027-01-01')
        self.assertEqual(res.night_ids.rate, 1700000)

    def test_mixed_period(self):
        res = self.create_reservation('2026-12-30', '2027-01-02')
        self.assertEqual(res.night_ids.mapped('rate'), [1190000, 1700000, 1190000])

    def test_season_change_does_not_recompute_old_nights(self):
        res = self.create_reservation('2027-01-15', '2027-01-17')
        self.weekend.percent = 50
        self.env.invalidate_all()
        self.assertEqual(res.night_ids.mapped('rate'), [977500, 977500])
        new_res = self.create_reservation('2027-01-15', '2027-01-17')
        self.assertEqual(new_res.night_ids.mapped('rate'), [1275000, 1275000])

    def test_new_override_does_not_recompute_old_nights(self):
        res = self.create_reservation('2027-01-13', '2027-01-14')
        self.Override.create({'rate_plan_id': self.plan.id, 'date': '2027-01-13', 'rate': 900000})
        self.env.invalidate_all()
        self.assertEqual(res.night_ids.rate, 850000)
        new_res = self.create_reservation('2027-01-13', '2027-01-14')
        self.assertEqual(new_res.night_ids.rate, 900000)

    def test_change_rate_plan_recomputes(self):
        breakfast = self.RatePlan.create({
            'name': 'Deluxe + Sarapan', 'room_type_id': self.deluxe.id,
            'meal_plan': 'breakfast', 'base_rate': 1000000,
        })
        res = self.create_reservation('2027-01-15', '2027-01-17')
        res.rate_plan_id = breakfast
        self.assertEqual(res.night_ids.mapped('rate'), [1000000, 1000000])
        self.assertEqual(res.total_amount, 2000000)

    def test_change_room_type_switches_default_plan(self):
        res = self.create_reservation('2027-01-13', '2027-01-14')
        res.room_type_id = self.superior
        self.assertEqual(res.rate_plan_id, self.superior_plan)
        self.assertEqual(res.night_ids.rate, 600000)
