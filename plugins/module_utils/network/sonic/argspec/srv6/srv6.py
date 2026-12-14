#
# -*- coding: utf-8 -*-
# Copyright 2026 Dell Inc. or its subsidiaries. All Rights Reserved.
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""
The arg spec for the sonic_srv6 module
"""
from __future__ import absolute_import, division, print_function
__metaclass__ = type


class Srv6Args(object):  # pylint: disable=R0903
    """The arg spec for the sonic_srv6 module
    """

    def __init__(self, **kwargs):
        pass

    argument_spec = {
        'config': {
            'options': {
                'locators': {
                    'elements': 'dict',
                    'options': {
                        'name': {'required': True, 'type': 'str'},
                        'prefix': {'type': 'str'},
                        'description': {'type': 'str'},
                        'format': {'choices': ['uncompressed', 'usid_f3216'], 'type': 'str'},
                        'static_sids': {
                            'elements': 'dict',
                            'options': {
                                'prefix': {'required': True, 'type': 'str'},
                                'behavior': {'choices': ['un', 'end'], 'type': 'str'},
                                'flavor': {'choices': ['none', 'usd'], 'type': 'str'},
                                'decap_dscp_mode': {'choices': ['pipe', 'uniform'], 'type': 'str'},
                                'enable': {'type': 'bool'}
                            },
                            'type': 'list'
                        }
                    },
                    'type': 'list'
                }
            },
            'type': 'dict'
        },
        'state': {
            'choices': ['merged', 'deleted', 'replaced', 'overridden'],
            'default': 'merged',
            'type': 'str'
        }
    }  # pylint: disable=C0301
