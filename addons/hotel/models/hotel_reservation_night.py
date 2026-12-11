from odoo import _, api, fields, models
from odoo.exceptions import UserError


class HotelReservationNight(models.Model):
    _name = 'hotel.reservation.night'
    _description = 'Malam Reservasi'
    _order = 'date'
    _rec_name = 'date'

    reservation_id = fields.Many2one(
        'hotel.reservation', string='Reservasi', required=True, ondelete='cascade', index=True)
    date = fields.Date(string='Tanggal', required=True)
    currency_id = fields.Many2one(related='reservation_id.currency_id', store=True)
    # Sengaja hanya bergantung pada tipe kamar, rate plan, dan tanggal:
    # perubahan musim/override tidak menghitung ulang malam yang sudah ada.
    # precompute: tarif dikunci saat baris dibuat, bukan saat flush.
    rate = fields.Monetary(
        string='Tarif', currency_field='currency_id',
        compute='_compute_rate', store=True, precompute=True)
    extra_amount = fields.Monetary(
        string='Extra Tamu', currency_field='currency_id',
        compute='_compute_extra_amount', store=True, precompute=True)
    total_amount = fields.Monetary(
        string='Total', currency_field='currency_id',
        compute='_compute_total_amount', store=True, precompute=True)
    is_billed = fields.Boolean(string='Sudah Ditagih', default=False)

    _sql_constraints = [
        ('reservation_date_unique', 'unique(reservation_id, date)',
         'Satu reservasi hanya boleh punya satu baris per tanggal.'),
    ]

    @api.depends('reservation_id.room_type_id', 'reservation_id.rate_plan_id', 'date')
    def _compute_rate(self):
        for night in self:
            plan = night.reservation_id.rate_plan_id
            night.rate = plan._get_rate_for_date(night.date) if plan and night.date else 0.0

    @api.depends('reservation_id.adults', 'reservation_id.room_type_id')
    def _compute_extra_amount(self):
        # Hanya extra dewasa; extra anak di luar cakupan.
        for night in self:
            room_type = night.reservation_id.room_type_id
            extra_adults = max(0, night.reservation_id.adults - room_type.base_capacity)
            night.extra_amount = extra_adults * room_type.extra_adult_rate

    @api.depends('rate', 'extra_amount')
    def _compute_total_amount(self):
        for night in self:
            night.total_amount = night.rate + night.extra_amount

    @api.ondelete(at_uninstall=False)
    def _unlink_except_billed(self):
        billed = self.filtered('is_billed')
        if billed:
            raise UserError(_(
                'Malam %(dates)s sudah ditagih dan tidak boleh dihapus.',
                dates=', '.join(str(d) for d in billed.mapped('date'))))
