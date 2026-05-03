from odoo import http
from odoo.http import request

class TrainingWebsiteController(http.Controller):

    @http.route('/select_training', type='http', auth='public', website=True)
    def select_training(self, q='', **kwargs):
        trainings = request.env['training.course'].sudo().search([
            ('active', '=', True),
            ('name', 'ilike', q)
        ], limit=50)

        return request.render(
            'gst_training_manager.training_select_page',
            {
                'trainings': trainings,
                'query': q,
            }
        )


