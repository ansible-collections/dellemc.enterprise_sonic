#
# -*- coding: utf-8 -*-
# Copyright 2026 Dell Inc. or its subsidiaries. All Rights Reserved.
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
"""
The sonic_srv6 class
It is in this file where the current configuration (as dict)
is compared to the provided configuration (as dict) and the command set
necessary to bring the current configuration to it's desired end-state is
created
"""
from __future__ import absolute_import, division, print_function
__metaclass__ = type

import ipaddress
from copy import deepcopy

from ansible.module_utils.connection import ConnectionError
from ansible_collections.ansible.netcommon.plugins.module_utils.network.common.cfg.base import (
    ConfigBase,
)
from ansible_collections.dellemc.enterprise_sonic.plugins.module_utils.network.sonic.facts.facts import Facts
from ansible_collections.dellemc.enterprise_sonic.plugins.module_utils.network.sonic.utils.utils import (
    remove_empties
)
from ansible_collections.dellemc.enterprise_sonic.plugins.module_utils.network.sonic.sonic import (
    edit_config,
    to_request
)
from ansible_collections.dellemc.enterprise_sonic.plugins.module_utils.network.sonic.utils.formatted_diff_utils import (
    get_formatted_config_diff
)

SRV6_PATH = 'data/openconfig-srv6:srv6'
LOCATORS_PATH = SRV6_PATH + '/locators'
SIDS_PATH = SRV6_PATH + '/openconfig-srv6-static:static/sids'
PATCH = 'patch'
DELETE = 'delete'

LOCATOR_ATTRS = ('prefix', 'description', 'format')
SID_ATTRS = ('behavior', 'flavor', 'decap_dscp_mode', 'enable')
# Locator attributes the device does not allow to change while the locator has SIDs
LOCATOR_SID_LOCKED_ATTRS = ('prefix', 'format')
# SID attributes the device does not allow to change while the SID is enabled
SID_ENABLE_LOCKED_ATTRS = ('behavior', 'decap_dscp_mode')

LOCATOR_OC_NAMES = {'prefix': 'prefix', 'description': 'description', 'format': 'format'}
SID_OC_NAMES = {'behavior': 'end-behavior', 'flavor': 'flavor', 'decap_dscp_mode': 'decap-dscp-mode', 'enable': 'enable'}
FORMAT_MAP = {'uncompressed': 'openconfig-srv6:UNCOMPRESSED', 'usid_f3216': 'openconfig-srv6:USID_F3216'}
BEHAVIOR_MAP = {'un': 'openconfig-srv6:UN', 'end': 'openconfig-srv6:END'}
FLAVOR_MAP = {'none': 'openconfig-srv6:F.NONE', 'usd': 'openconfig-srv6:F.USD'}
DECAP_MAP = {'pipe': 'PIPE', 'uniform': 'UNIFORM'}


class Srv6(ConfigBase):
    """
    The sonic_srv6 class
    """

    gather_subset = [
        '!all',
        '!min',
    ]

    gather_network_resources = [
        'srv6',
    ]

    def __init__(self, module):
        super(Srv6, self).__init__(module)

    def get_srv6_facts(self):
        """ Get the 'facts' (the current configuration)

        :rtype: A dictionary
        :returns: The current configuration as a dictionary
        """
        facts, _warnings = Facts(self._module).get_facts(self.gather_subset, self.gather_network_resources)
        srv6_facts = facts['ansible_network_resources'].get('srv6')
        if not srv6_facts:
            return {}
        return srv6_facts

    def execute_module(self):
        """ Execute the module

        :rtype: A dictionary
        :returns: The result from module execution
        """
        result = {'changed': False}

        existing_srv6_facts = self.get_srv6_facts()
        commands, requests, new_config = self.set_config(existing_srv6_facts)
        if commands and requests:
            if not self._module.check_mode:
                try:
                    edit_config(self._module, to_request(self._module, requests))
                except ConnectionError as exc:
                    self._module.fail_json(msg=str(exc), code=exc.code)
            result['changed'] = True
        result['commands'] = commands
        result['before'] = existing_srv6_facts
        old_config = existing_srv6_facts

        if self._module.check_mode:
            result['after_generated'] = new_config
        else:
            new_config = self.get_srv6_facts()
            if result['changed']:
                result['after'] = new_config
        if self._module._diff:
            result['diff'] = get_formatted_config_diff(old_config, new_config, self._module._verbosity)

        return result

    def set_config(self, existing_srv6_facts):
        """ Collect the configuration from the args passed to the module,
            collect the current configuration (as a dict from facts)

        :rtype: A tuple
        :returns: the commands, the requests and the resulting configuration
        """
        want = self.normalize(remove_empties(self._module.params['config']) or {})
        have = self.normalize(existing_srv6_facts)
        state = self._module.params['state']

        if state == 'merged':
            target = self.get_merged_target(want, have)
        elif state == 'replaced':
            target = self.get_replaced_target(want, have)
        elif state == 'overridden':
            target = deepcopy(want)
        else:
            target = self.get_deleted_target(want, have)

        requests = self.get_requests(have, target, state)
        commands = self.get_commands(have, target, state) if requests else []
        return commands, requests, self.denormalize(target)

    # ---------- normalized form: {locator_name: {attr: value, 'static_sids': {sid_prefix: {attr: value}}}} ----------

    def normalize(self, config):
        """Convert argspec-format configuration into dictionaries keyed by locator name and SID prefix"""
        locators = {}
        for loc in (config or {}).get('locators') or []:
            entry = dict((k, v) for k, v in loc.items() if k in LOCATOR_ATTRS and v is not None)
            if entry.get('prefix'):
                entry['prefix'] = self.normalize_prefix(entry['prefix'])
            sids = {}
            for sid in loc.get('static_sids') or []:
                sid_entry = dict((k, v) for k, v in sid.items() if k in SID_ATTRS and v is not None)
                sids[self.normalize_prefix(sid['prefix'])] = sid_entry
            if sids or 'static_sids' in loc:
                entry['static_sids'] = sids
            locators[loc['name']] = entry
        return locators

    def normalize_prefix(self, prefix):
        """Return an IPv6 prefix in canonical compressed form (host bits are kept, the device validates them)"""
        try:
            interface = ipaddress.ip_interface(str(prefix))
        except ValueError:
            self._module.fail_json(msg='Invalid IPv6 prefix: %s' % prefix)
        if interface.version != 6 or '/' not in prefix:
            self._module.fail_json(msg='Invalid IPv6 prefix: %s' % prefix)
        return str(interface)

    @staticmethod
    def denormalize(locators):
        """Convert the normalized form back into argspec format, sorted by locator name and SID prefix"""
        loc_list = []
        for name in sorted(locators):
            loc = locators[name]
            entry = {'name': name}
            entry.update(dict((k, v) for k, v in loc.items() if k != 'static_sids'))
            if loc.get('static_sids'):
                entry['static_sids'] = []
                for prefix in sorted(loc['static_sids']):
                    sid = {'prefix': prefix}
                    sid.update(loc['static_sids'][prefix])
                    entry['static_sids'].append(sid)
            loc_list.append(entry)
        return {'locators': loc_list} if loc_list else {}

    # ---------- desired end state per state ----------

    @staticmethod
    def get_merged_target(want, have):
        """Existing configuration with the specified attributes, locators and SIDs merged in"""
        target = deepcopy(have)
        for name, loc in want.items():
            t_loc = target.setdefault(name, {})
            for attr in LOCATOR_ATTRS:
                if attr in loc:
                    t_loc[attr] = loc[attr]
            for prefix, sid in (loc.get('static_sids') or {}).items():
                t_loc.setdefault('static_sids', {}).setdefault(prefix, {}).update(sid)
        return target

    @staticmethod
    def get_replaced_target(want, have):
        """Existing configuration with each specified locator (and its SIDs) replaced by the specified one"""
        target = deepcopy(have)
        for name, loc in want.items():
            target[name] = deepcopy(loc)
        return target

    @staticmethod
    def get_deleted_target(want, have):
        """Existing configuration without the specified locators, SIDs and attributes.
        Attributes are deleted only when the specified value matches the configured value."""
        if not want:
            return {}
        target = deepcopy(have)
        for name, loc in want.items():
            if name not in target:
                continue
            t_loc = target[name]
            loc_attrs = [attr for attr in LOCATOR_ATTRS if attr in loc]
            if not loc_attrs and 'static_sids' not in loc:
                target.pop(name)
                continue
            for attr in loc_attrs:
                if t_loc.get(attr) == loc[attr]:
                    t_loc.pop(attr)
            for prefix, sid in (loc.get('static_sids') or {}).items():
                t_sids = t_loc.get('static_sids') or {}
                if prefix not in t_sids:
                    continue
                if not sid:
                    t_sids.pop(prefix)
                    continue
                for attr, value in sid.items():
                    if t_sids[prefix].get(attr) == value:
                        t_sids[prefix].pop(attr)
            if 'static_sids' in t_loc and not t_loc['static_sids']:
                t_loc.pop('static_sids')
        return target

    # ---------- requests ----------

    def get_requests(self, have, target, state):
        """Return the ordered REST requests that turn 'have' into 'target'.

        Order: disable SIDs that change locked attributes, delete SIDs, delete SID attributes,
        delete locator attributes and locators, then PATCH locators and PATCH SIDs.
        """
        disable_sids, delete_sids, delete_sid_attrs, delete_loc_attrs, delete_locs = [], [], [], [], []
        # Device state after the delete phase, used to compute what still needs to be PATCHed
        interim = deepcopy(have)

        for name, h_loc in have.items():
            h_sids = h_loc.get('static_sids') or {}
            t_loc = target.get(name)
            if t_loc is None:
                delete_sids.extend((name, prefix) for prefix in sorted(h_sids))
                delete_locs.append(name)
                interim.pop(name)
                continue

            t_sids = t_loc.get('static_sids') or {}
            locked_change = [attr for attr in LOCATOR_SID_LOCKED_ATTRS if h_loc.get(attr) != t_loc.get(attr)]
            if locked_change and h_sids:
                if t_sids and state in ('merged', 'deleted'):
                    self._module.fail_json(
                        msg='Cannot change %s of locator %s while it has static SIDs; remove the SIDs first or use '
                            'state replaced or overridden.' % (' and '.join(locked_change), name))
                # SIDs must be removed before the locator prefix or format can change; target SIDs are re-added
                delete_sids.extend((name, prefix) for prefix in sorted(h_sids))
                interim[name].pop('static_sids', None)
                h_sids = {}

            for prefix in sorted(h_sids):
                h_sid = h_sids[prefix]
                t_sid = t_sids.get(prefix)
                if t_sid is None:
                    delete_sids.append((name, prefix))
                    interim[name]['static_sids'].pop(prefix)
                    continue
                i_sid = interim[name]['static_sids'][prefix]
                if h_sid.get('enable') and (not t_sid.get('enable') or
                                            any(h_sid.get(attr) != t_sid.get(attr) for attr in SID_ENABLE_LOCKED_ATTRS)):
                    disable_sids.append((name, prefix))
                    i_sid['enable'] = False
                for attr in ('behavior', 'flavor', 'decap_dscp_mode'):
                    if attr in h_sid and attr not in t_sid:
                        delete_sid_attrs.append((name, prefix, attr))
                        i_sid.pop(attr)

            for attr in LOCATOR_ATTRS:
                if attr in h_loc and attr not in t_loc:
                    delete_loc_attrs.append((name, attr))
                    interim[name].pop(attr)

        requests = []
        if disable_sids:
            requests.append(self.get_sids_patch_request([(name, prefix, {'enable': False}) for name, prefix in disable_sids]))
        requests.extend(self.get_delete_sid_request(name, prefix) for name, prefix in delete_sids)
        requests.extend(self.get_delete_sid_request(name, prefix, attr) for name, prefix, attr in delete_sid_attrs)
        requests.extend(self.get_delete_locator_request(name, attr) for name, attr in delete_loc_attrs)
        requests.extend(self.get_delete_locator_request(name) for name in delete_locs)

        loc_updates, sid_updates = [], []
        for name in sorted(target):
            t_loc = target[name]
            i_loc = interim.get(name)
            changed = dict((attr, t_loc[attr]) for attr in LOCATOR_ATTRS
                           if attr in t_loc and (i_loc is None or i_loc.get(attr) != t_loc[attr]))
            if changed or i_loc is None:
                loc_updates.append((name, changed))
            i_sids = (i_loc or {}).get('static_sids') or {}
            for prefix in sorted(t_loc.get('static_sids') or {}):
                t_sid = t_loc['static_sids'][prefix]
                i_sid = i_sids.get(prefix)
                changed = {}
                for attr in SID_ATTRS:
                    if attr not in t_sid:
                        continue
                    if attr == 'enable':
                        if bool(t_sid['enable']) != bool((i_sid or {}).get('enable')) or (i_sid is None and t_sid['enable'] is False):
                            changed['enable'] = t_sid['enable']
                    elif i_sid is None or i_sid.get(attr) != t_sid[attr]:
                        changed[attr] = t_sid[attr]
                if changed or i_sid is None:
                    sid_updates.append((name, prefix, changed))
            if 'prefix' not in t_loc and t_loc.get('static_sids'):
                self._module.fail_json(msg='Locator %s needs a prefix to have static SIDs.' % name)

        if loc_updates:
            requests.append(self.get_locators_patch_request(loc_updates))
        if sid_updates:
            requests.append(self.get_sids_patch_request(sid_updates))
        return requests

    @staticmethod
    def get_locators_patch_request(updates):
        """PATCH for the given locators; updates is a list of (name, {attr: value})"""
        locators = []
        for name, attrs in updates:
            cfg = {'name': name}
            for attr, value in attrs.items():
                cfg[LOCATOR_OC_NAMES[attr]] = FORMAT_MAP[value] if attr == 'format' else value
            locators.append({'name': name, 'config': cfg})
        return {'path': LOCATORS_PATH, 'method': PATCH, 'data': {'openconfig-srv6:locators': {'locator': locators}}}

    @staticmethod
    def get_sids_patch_request(updates):
        """PATCH for the given static SIDs; updates is a list of (locator, prefix, {attr: value})"""
        sids = []
        for name, prefix, attrs in updates:
            cfg = {'locator': name, 'prefix': prefix}
            for attr, value in attrs.items():
                if attr == 'behavior':
                    value = BEHAVIOR_MAP[value]
                elif attr == 'flavor':
                    value = FLAVOR_MAP[value]
                elif attr == 'decap_dscp_mode':
                    value = DECAP_MAP[value]
                cfg[SID_OC_NAMES[attr]] = value
            sids.append({'locator': name, 'prefix': prefix, 'config': cfg})
        return {'path': SIDS_PATH, 'method': PATCH, 'data': {'openconfig-srv6-static:sids': {'sid': sids}}}

    @staticmethod
    def get_delete_locator_request(name, attr=None):
        """DELETE for a locator, or one of its attributes"""
        url = '%s/locator=%s' % (LOCATORS_PATH, name)
        if attr:
            url += '/config/%s' % LOCATOR_OC_NAMES[attr]
        return {'path': url, 'method': DELETE}

    @staticmethod
    def get_delete_sid_request(name, prefix, attr=None):
        """DELETE for a static SID, or one of its attributes"""
        url = '%s/sid=%s,%s' % (SIDS_PATH, name, prefix.replace('/', '%2F'))
        if attr:
            url += '/config/%s' % SID_OC_NAMES[attr]
        return {'path': url, 'method': DELETE}

    # ---------- commands (returned to the user) ----------

    def get_commands(self, have, target, state):
        """Return the removed configuration (state deleted) and the added/changed configuration (module state)"""
        removed, added = {}, {}
        for name, h_loc in have.items():
            t_loc = target.get(name)
            if t_loc is None:
                removed[name] = deepcopy(h_loc)
                continue
            r_loc = dict((attr, h_loc[attr]) for attr in LOCATOR_ATTRS if attr in h_loc and t_loc.get(attr) != h_loc[attr]
                         and attr not in t_loc)
            t_sids = t_loc.get('static_sids') or {}
            r_sids = {}
            for prefix, h_sid in (h_loc.get('static_sids') or {}).items():
                if prefix not in t_sids:
                    r_sids[prefix] = deepcopy(h_sid)
                else:
                    r_sid = dict((attr, h_sid[attr]) for attr in SID_ATTRS if attr in h_sid and attr not in t_sids[prefix])
                    if r_sid:
                        r_sids[prefix] = r_sid
            if r_sids:
                r_loc['static_sids'] = r_sids
            if r_loc:
                removed[name] = r_loc
        for name, t_loc in target.items():
            h_loc = have.get(name)
            if h_loc is None:
                added[name] = deepcopy(t_loc)
                continue
            a_loc = dict((attr, t_loc[attr]) for attr in LOCATOR_ATTRS if attr in t_loc and h_loc.get(attr) != t_loc[attr])
            h_sids = h_loc.get('static_sids') or {}
            a_sids = {}
            for prefix, t_sid in (t_loc.get('static_sids') or {}).items():
                h_sid = h_sids.get(prefix)
                if h_sid is None:
                    a_sids[prefix] = deepcopy(t_sid)
                else:
                    a_sid = dict((attr, t_sid[attr]) for attr in SID_ATTRS if attr in t_sid and h_sid.get(attr) != t_sid[attr])
                    if a_sid:
                        a_sids[prefix] = a_sid
            if a_sids:
                a_loc['static_sids'] = a_sids
            if a_loc:
                added[name] = a_loc

        commands = []
        if removed:
            commands.append(dict(self.denormalize(removed), state='deleted'))
        if added and state != 'deleted':
            commands.append(dict(self.denormalize(added), state=state))
        return commands
