#
# -*- coding: utf-8 -*-
# Copyright 2026 Dell Inc. or its subsidiaries. All Rights Reserved.
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
"""
The sonic srv6 fact class
It is in this file the configuration is collected from the device
for a given resource, parsed, and the facts tree is populated
based on the configuration.
"""
from __future__ import absolute_import, division, print_function
__metaclass__ = type

from copy import deepcopy
from ansible.module_utils.connection import ConnectionError
from ansible_collections.ansible.netcommon.plugins.module_utils.network.common import (
    utils,
)
from ansible_collections.dellemc.enterprise_sonic.plugins.module_utils.network.sonic.utils.utils import (
    remove_empties
)
from ansible_collections.dellemc.enterprise_sonic.plugins.module_utils.network.sonic.argspec.srv6.srv6 import Srv6Args
from ansible_collections.dellemc.enterprise_sonic.plugins.module_utils.network.sonic.sonic import (
    to_request,
    edit_config
)

SRV6_PATH = 'data/openconfig-srv6:srv6'
FORMAT_MAP = {'UNCOMPRESSED': 'uncompressed', 'USID_F3216': 'usid_f3216'}
BEHAVIOR_MAP = {'UN': 'un', 'END': 'end'}
FLAVOR_MAP = {'F.NONE': 'none', 'F.USD': 'usd'}
DECAP_MAP = {'PIPE': 'pipe', 'UNIFORM': 'uniform'}


def strip_module_prefix(value):
    """Return an identityref value without its module prefix (e.g. 'openconfig-srv6:UN' -> 'UN')"""
    return value.split(':')[-1] if isinstance(value, str) else value


class Srv6Facts(object):
    """ The sonic srv6 fact class
    """

    def __init__(self, module, subspec='config', options='options'):
        self._module = module
        self.argument_spec = Srv6Args.argument_spec
        spec = deepcopy(self.argument_spec)
        if subspec:
            if options:
                facts_argument_spec = spec[subspec][options]
            else:
                facts_argument_spec = spec[subspec]
        else:
            facts_argument_spec = spec

        self.generated_spec = utils.generate_dict(facts_argument_spec)

    def populate_facts(self, connection, ansible_facts, data=None):
        """ Populate the facts for srv6
        :param connection: the device connection
        :param ansible_facts: Facts dictionary
        :param data: previously collected conf
        :rtype: dictionary
        :returns: facts
        """
        if not data:
            cfg = self.get_config(self._module)
            data = self.parse_srv6(cfg)
        facts = {}
        if data:
            params = utils.validate_config(self.argument_spec, {'config': data})
            facts['srv6'] = remove_empties(params['config'])
        ansible_facts['ansible_network_resources'].update(facts)
        return ansible_facts

    @staticmethod
    def get_config(module):
        """Return the openconfig-srv6:srv6 container from the device ({} if not present)"""
        request = {'path': SRV6_PATH, 'method': 'get'}
        try:
            response = edit_config(module, to_request(module, request))
        except ConnectionError as exc:
            if 'Resource not found' in str(exc) or getattr(exc, 'code', None) == 404:
                return {}
            module.fail_json(msg=str(exc), code=exc.code)
        if response and len(response[0]) > 1 and isinstance(response[0][1], dict):
            return response[0][1].get('openconfig-srv6:srv6', {})
        return {}

    @staticmethod
    def parse_srv6(cfg):
        """Convert the OpenConfig SRv6 data into the argspec format"""
        locators = {}
        for loc in (cfg.get('locators') or {}).get('locator', []):
            loc_cfg = loc.get('config') or {}
            name = loc_cfg.get('name') or loc.get('name')
            if not name:
                continue
            entry = {'name': name}
            if loc_cfg.get('prefix'):
                entry['prefix'] = loc_cfg['prefix']
            if loc_cfg.get('description') is not None:
                entry['description'] = loc_cfg['description']
            if loc_cfg.get('format'):
                entry['format'] = FORMAT_MAP.get(strip_module_prefix(loc_cfg['format']))
            locators[name] = entry

        static = cfg.get('openconfig-srv6-static:static') or cfg.get('static') or {}
        for sid in (static.get('sids') or {}).get('sid', []):
            sid_cfg = sid.get('config') or {}
            loc_name = sid_cfg.get('locator') or sid.get('locator')
            prefix = sid_cfg.get('prefix') or sid.get('prefix')
            if not loc_name or not prefix:
                continue
            entry = {'prefix': prefix}
            if sid_cfg.get('end-behavior'):
                entry['behavior'] = BEHAVIOR_MAP.get(strip_module_prefix(sid_cfg['end-behavior']))
            if sid_cfg.get('flavor'):
                entry['flavor'] = FLAVOR_MAP.get(strip_module_prefix(sid_cfg['flavor']))
            if sid_cfg.get('decap-dscp-mode'):
                entry['decap_dscp_mode'] = DECAP_MAP.get(strip_module_prefix(sid_cfg['decap-dscp-mode']))
            if sid_cfg.get('enable') is not None:
                entry['enable'] = sid_cfg['enable']
            locators.setdefault(loc_name, {'name': loc_name}).setdefault('static_sids', []).append(entry)

        return {'locators': list(locators.values())} if locators else {}
