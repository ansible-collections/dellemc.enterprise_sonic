#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright 2026 Dell Inc. or its subsidiaries. All Rights Reserved.
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""
The module file for sonic_srv6
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = """
---
module: sonic_srv6
version_added: "4.2.0"
notes:
  - Tested against Enterprise SONiC Distribution by Dell Technologies.
  - Supports C(check_mode).
  - SRv6 must be supported by the platform. On platforms without SRv6 support, or with
    a supported SID scale of 0 (for example SONiC VS), the device rejects the configuration.
  - The device requires a locator prefix length of 32 and a static SID prefix length of 48,
    with the host part all zeroes, and each SID prefix within its locator prefix.
  - The prefix and format of a locator cannot change while the locator has static SIDs.
    With I(state=replaced) or I(state=overridden) the module removes the SIDs of the locator
    first and adds the specified SIDs back; with I(state=merged) the module fails instead.
  - The behavior and decap DSCP mode of a static SID cannot change while the SID is enabled.
    The module disables the SID, applies the change and enables it again.
short_description: Manage SRv6 locators and static SIDs on SONiC
description:
  - This module provides configuration management of SRv6 locators and static SIDs
    for devices running SONiC.
author: "Haemanthi Sree K R (@haemanthisree)"
options:
  config:
    description:
      - SRv6 configuration.
    type: dict
    suboptions:
      locators:
        description:
          - List of SRv6 locators.
        type: list
        elements: dict
        suboptions:
          name:
            description:
              - Name of the locator (up to 15 characters).
            type: str
            required: true
          prefix:
            description:
              - IPv6 prefix of the locator, for example C(fc00:1::/32).
            type: str
          description:
            description:
              - Description of the locator.
            type: str
          format:
            description:
              - SID format of the locator.
            type: str
            choices: ['uncompressed', 'usid_f3216']
          static_sids:
            description:
              - List of static SIDs allocated from the locator.
            type: list
            elements: dict
            suboptions:
              prefix:
                description:
                  - IPv6 prefix of the SID, for example C(fc00:1:1::/48).
                type: str
                required: true
              behavior:
                description:
                  - Endpoint behavior of the SID.
                type: str
                choices: ['un', 'end']
              flavor:
                description:
                  - Flavor of the SID behavior.
                type: str
                choices: ['none', 'usd']
              decap_dscp_mode:
                description:
                  - DSCP mode used when decapsulating packets.
                type: str
                choices: ['pipe', 'uniform']
              enable:
                description:
                  - Enable the SID.
                type: bool
  state:
    description:
      - The state of the configuration after module completion.
      - C(merged) - Merges provided SRv6 configuration with on-device configuration.
      - C(replaced) - Replaces on-device configuration of the specified locators (including their static SIDs)
        with the provided configuration.
      - C(overridden) - Overrides all on-device SRv6 configuration with the provided configuration.
      - C(deleted) - Deletes on-device SRv6 configuration. A locator specified with only its name is deleted
        with its static SIDs; a SID specified with only its prefix is deleted; other specified attributes
        are deleted when their value matches the configured value.
    type: str
    choices: ['merged', 'deleted', 'replaced', 'overridden']
    default: merged
"""

EXAMPLES = """
# Using "merged" state
#
# Before state:
# -------------
#
# sonic# show running-configuration sr
# (No SRv6 configuration present)

- name: Merge SRv6 configuration
  dellemc.enterprise_sonic.sonic_srv6:
    config:
      locators:
        - name: LOC1
          prefix: fc00:1::/32
          description: plane-a
          format: usid_f3216
          static_sids:
            - prefix: fc00:1:1::/48
              behavior: un
              decap_dscp_mode: pipe
              enable: true
    state: merged

# After state:
# ------------
#
# sonic# show running-configuration sr
# segment-routing
#  !
#  srv6
#   !
#   locator LOC1
#    prefix fc00:1::/32
#    description plane-a
#    format usid-f3216
#    !
#    static
#     !
#     sid fc00:1:1::/48
#      behavior un
#      decap-dscp-mode pipe
#      enable


# Using "replaced" state
#
# Before state:
# -------------
#
# sonic# show running-configuration sr
# segment-routing
#  !
#  srv6
#   !
#   locator LOC1
#    prefix fc00:1::/32
#    description plane-a
#    format usid-f3216
#    !
#    static
#     !
#     sid fc00:1:1::/48
#      behavior un
#      decap-dscp-mode pipe
#      enable

- name: Replace the configuration of locator LOC1
  dellemc.enterprise_sonic.sonic_srv6:
    config:
      locators:
        - name: LOC1
          prefix: fc00:1::/32
          format: usid_f3216
          static_sids:
            - prefix: fc00:1:2::/48
              behavior: un
              enable: true
    state: replaced

# After state:
# ------------
#
# sonic# show running-configuration sr
# segment-routing
#  !
#  srv6
#   !
#   locator LOC1
#    prefix fc00:1::/32
#    format usid-f3216
#    !
#    static
#     !
#     sid fc00:1:2::/48
#      behavior un
#      enable


# Using "overridden" state
#
# Before state:
# -------------
#
# sonic# show running-configuration sr
# segment-routing
#  !
#  srv6
#   !
#   locator LOC1
#    prefix fc00:1::/32
#    format usid-f3216
#   !
#   locator LOC2
#    prefix fc00:2::/32

- name: Override all SRv6 configuration
  dellemc.enterprise_sonic.sonic_srv6:
    config:
      locators:
        - name: LOC3
          prefix: fc00:3::/32
          format: usid_f3216
    state: overridden

# After state:
# ------------
#
# sonic# show running-configuration sr
# segment-routing
#  !
#  srv6
#   !
#   locator LOC3
#    prefix fc00:3::/32
#    format usid-f3216


# Using "deleted" state
#
# Before state:
# -------------
#
# sonic# show running-configuration sr
# segment-routing
#  !
#  srv6
#   !
#   locator LOC1
#    prefix fc00:1::/32
#    description plane-a
#    format usid-f3216
#    !
#    static
#     !
#     sid fc00:1:1::/48
#      behavior un
#      enable
#     !
#     sid fc00:1:2::/48
#      behavior un
#      enable
#   !
#   locator LOC2
#    prefix fc00:2::/32

- name: Delete a description, a SID and a locator
  dellemc.enterprise_sonic.sonic_srv6:
    config:
      locators:
        - name: LOC1
          description: plane-a
          static_sids:
            - prefix: fc00:1:2::/48
        - name: LOC2
    state: deleted

# After state:
# ------------
#
# sonic# show running-configuration sr
# segment-routing
#  !
#  srv6
#   !
#   locator LOC1
#    prefix fc00:1::/32
#    format usid-f3216
#    !
#    static
#     !
#     sid fc00:1:1::/48
#      behavior un
#      enable


- name: Delete all SRv6 configuration
  dellemc.enterprise_sonic.sonic_srv6:
    config:
    state: deleted
"""

RETURN = """
before:
  description: The configuration prior to the module invocation.
  returned: always
  type: dict
after:
  description: The configuration resulting from module invocation.
  returned: when changed
  type: dict
after_generated:
  description: The generated configuration from module invocation.
  returned: when C(check_mode)
  type: dict
commands:
  description: The set of commands pushed to the remote device.
  returned: always
  type: list
  sample: ['command 1', 'command 2', 'command 3']
"""


from ansible.module_utils.basic import AnsibleModule
from ansible_collections.dellemc.enterprise_sonic.plugins.module_utils.network.sonic.argspec.srv6.srv6 import Srv6Args
from ansible_collections.dellemc.enterprise_sonic.plugins.module_utils.network.sonic.config.srv6.srv6 import Srv6


def main():
    """
    Main entry point for module execution

    :returns: the result form module invocation
    """
    module = AnsibleModule(argument_spec=Srv6Args.argument_spec,
                           supports_check_mode=True)

    result = Srv6(module).execute_module()
    module.exit_json(**result)


if __name__ == '__main__':
    main()
