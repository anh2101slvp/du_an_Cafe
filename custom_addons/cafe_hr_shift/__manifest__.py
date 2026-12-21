# -*- coding: utf-8 -*-
{
    'name': 'Xếp Ca làm việc & Chặn trùng ca',
    'version': '17.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Phân ca làm việc part-time, hiển thị Calendar View và chặn xếp trùng ca',
    'author': 'Thành viên 3 - Nhóm BTL Mã nguồn mở',
    'depends': ['cafe_hr_base'],
    'data': [
        'security/ir.model.access.csv',
        'views/shift_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}