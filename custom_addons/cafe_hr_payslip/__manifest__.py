# -*- coding: utf-8 -*-
{
    'name': 'Chấm công & Tính lương Ca Part-time',
    'version': '17.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Quản lý phiếu tính lương theo giờ, hệ số ca tối/cuối tuần, thưởng và phạt',
    'author': 'Thành viên 4 - Nhóm BTL Mã nguồn mở',
    'depends': ['cafe_hr_base'],
    'data': [
        'security/ir.model.access.csv',
        'views/payslip_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}