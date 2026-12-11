from odoo.tests import TransactionCase

WEEKEND_ONLY = {
    'apply_mon': False, 'apply_tue': False, 'apply_wed': False, 'apply_thu': False,
    'apply_fri': True, 'apply_sat': True, 'apply_sun': False,
}


class HotelTestCommon(TransactionCase):
    """Data contoh PRD: Deluxe King 850.000, Akhir Pekan (Jum, Sab) +15%."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Reservation = cls.env['hotel.reservation']
        cls.RatePlan = cls.env['hotel.rate.plan']
        cls.Season = cls.env['hotel.rate.season']
        cls.Override = cls.env['hotel.rate.override']

        cls.partner = cls.env['res.partner'].create({'name': 'Budi Santoso'})

        cls.deluxe = cls.env['hotel.room.type'].create({
            'name': 'Deluxe King', 'code': 'TDLK',
            'base_capacity': 2, 'max_capacity': 4,
            'base_rate': 850000, 'extra_adult_rate': 200000,
        })
        cls.superior = cls.env['hotel.room.type'].create({
            'name': 'Superior Twin', 'code': 'TSUP',
            'base_capacity': 2, 'max_capacity': 3,
            'base_rate': 600000, 'extra_adult_rate': 150000,
        })
        cls.plan = cls.RatePlan.create({
            'name': 'Deluxe Room Only', 'room_type_id': cls.deluxe.id, 'is_default': True,
        })
        cls.superior_plan = cls.RatePlan.create({
            'name': 'Superior Room Only', 'room_type_id': cls.superior.id, 'is_default': True,
        })
        cls.weekend = cls.Season.create(dict(
            WEEKEND_ONLY, rate_plan_id=cls.plan.id, name='Akhir Pekan',
            date_start='2026-01-01', date_end='2027-12-31', percent=15, priority=10,
        ))
        cls.room_deluxe = cls.env['hotel.room'].create({
            'name': 'T101', 'floor': 1, 'room_type_id': cls.deluxe.id,
        })
        cls.room_superior = cls.env['hotel.room'].create({
            'name': 'T201', 'floor': 2, 'room_type_id': cls.superior.id,
        })

    def create_reservation(self, check_in, check_out, adults=2, children=0, **vals):
        values = {
            'partner_id': self.partner.id,
            'room_type_id': self.deluxe.id,
            'check_in': check_in,
            'check_out': check_out,
            'adults': adults,
            'children': children,
        }
        values.update(vals)
        return self.Reservation.create(values)
