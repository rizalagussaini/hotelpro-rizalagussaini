from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class HotelRatePlan(models.Model):
    _name = 'hotel.rate.plan'
    _description = 'Rate Plan'
    _order = 'room_type_id, is_default desc, name'

    name = fields.Char(string='Nama', required=True)
    room_type_id = fields.Many2one(
        'hotel.room.type', string='Tipe Kamar', required=True, ondelete='cascade')
    meal_plan = fields.Selection([
        ('room_only', 'Tanpa Makan'),
        ('breakfast', 'Dengan Sarapan'),
        ('half_board', 'Half Board'),
        ('full_board', 'Full Board'),
    ], string='Paket Makan', required=True, default='room_only')
    currency_id = fields.Many2one(related='room_type_id.currency_id', store=True)
    base_rate = fields.Monetary(
        string='Tarif Dasar', currency_field='currency_id',
        compute='_compute_base_rate', store=True, readonly=False,
        help='Awalnya diambil dari tarif dasar tipe kamar, boleh diubah.',
    )
    is_default = fields.Boolean(string='Default')
    season_ids = fields.One2many('hotel.rate.season', 'rate_plan_id', string='Musim')
    override_ids = fields.One2many('hotel.rate.override', 'rate_plan_id', string='Override')
    active = fields.Boolean(string='Aktif', default=True)

    @api.depends('room_type_id')
    def _compute_base_rate(self):
        for rec in self:
            rec.base_rate = rec.room_type_id.base_rate

    @api.constrains('base_rate')
    def _check_base_rate(self):
        for rec in self:
            if rec.base_rate < 0:
                raise ValidationError(_(
                    'Tarif dasar rate plan %(name)s tidak boleh negatif.', name=rec.name))

    @api.constrains('is_default', 'room_type_id')
    def _check_single_default(self):
        for rec in self.filtered('is_default'):
            others = self.search_count([
                ('id', '!=', rec.id),
                ('room_type_id', '=', rec.room_type_id.id),
                ('is_default', '=', True),
            ])
            if others:
                raise ValidationError(_(
                    'Tipe kamar %(type)s sudah punya rate plan default. '
                    'Hanya boleh ada 1 rate plan default per tipe kamar.',
                    type=rec.room_type_id.name))

    def _get_rate_for_date(self, date):
        """Tarif satu malam: override > musim prioritas tertinggi > tarif dasar."""
        self.ensure_one()
        override = self.override_ids.filtered(lambda o: o.date == date)[:1]
        if override:
            return override.rate
        seasons = self.season_ids.filtered(lambda s: s._applies_to(date))
        if seasons:
            season = seasons.sorted(key=lambda s: (s.priority, s.id), reverse=True)[0]
            return self.currency_id.round(self.base_rate * (100 + season.percent) / 100)
        return self.base_rate
