from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class HotelRateOverride(models.Model):
    _name = 'hotel.rate.override'
    _description = 'Override Tarif'
    _order = 'date'
    _rec_name = 'date'

    rate_plan_id = fields.Many2one(
        'hotel.rate.plan', string='Rate Plan', required=True, ondelete='cascade')
    date = fields.Date(string='Tanggal', required=True)
    currency_id = fields.Many2one(related='rate_plan_id.currency_id', store=True)
    rate = fields.Monetary(string='Tarif', currency_field='currency_id', required=True)

    _sql_constraints = [
        ('rate_plan_date_unique', 'unique(rate_plan_id, date)',
         'Override untuk rate plan dan tanggal ini sudah ada.'),
    ]

    @api.constrains('rate')
    def _check_rate(self):
        for rec in self:
            if rec.rate < 0:
                raise ValidationError(_('Tarif override tidak boleh negatif.'))
