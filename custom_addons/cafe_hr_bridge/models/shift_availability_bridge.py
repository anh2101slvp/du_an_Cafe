from odoo import api, fields, models, _
from odoo.exceptions import UserError


class HrParttimeShiftBridge(models.Model):
    _inherit = 'hr.parttime.shift'

    availability_id = fields.Many2one(
        'hr.parttime.availability',
        string='Từ lịch rảnh đã duyệt',
        domain="[('state', '=', 'approved')]",
        ondelete='set null',
    )

    @api.onchange('availability_id')
    def _onchange_availability_id(self):
        if not self.availability_id:
            return
        av = self.availability_id
        self.employee_id = av.employee_id
        self.shift_date = av.register_date
        if av.shift_slot in ('morning', 'afternoon', 'evening'):
            self.shift_type = av.shift_slot


class HrParttimeAvailabilityBridge(models.Model):
    _inherit = 'hr.parttime.availability'

    shift_ids = fields.One2many(
        'hr.parttime.shift',
        'availability_id',
        string='Ca đã tạo',
    )
    shift_count = fields.Integer(
        string='Số ca đã xếp',
        compute='_compute_shift_count',
    )

    @api.depends('shift_ids')
    def _compute_shift_count(self):
        for rec in self:
            rec.shift_count = len(rec.shift_ids)

    def action_create_shift(self):
        """Tạo nhanh ca làm việc từ phiếu lịch rảnh đã duyệt."""
        self.ensure_one()
        if self.state != 'approved':
            raise UserError(_('Chỉ có thể tạo ca làm việc từ lịch rảnh đã được duyệt.'))

        return {
            'name': _('Xếp ca làm việc'),
            'type': 'ir.actions.act_window',
            'res_model': 'hr.parttime.shift',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_availability_id': self.id,
                'default_employee_id': self.employee_id.id,
                'default_shift_date': self.register_date,
                'default_shift_type': self.shift_slot if self.shift_slot in ('morning', 'afternoon', 'evening') else 'morning',
            },
        }