from __future__ import absolute_import, division, print_function

__metaclass__ = type

from ansible_collections.dellemc.enterprise_sonic.tests.unit.compat.mock import (
    patch,
)
from ansible_collections.dellemc.enterprise_sonic.plugins.modules import (
    sonic_srv6,
)
from ansible_collections.dellemc.enterprise_sonic.tests.unit.modules.utils import (
    set_module_args,
)
from .sonic_module import TestSonicModule


class TestSonicSrv6Module(TestSonicModule):
    module = sonic_srv6

    @classmethod
    def setUpClass(cls):
        cls.mock_facts_edit_config = patch(
            "ansible_collections.dellemc.enterprise_sonic.plugins.module_utils.network.sonic.facts.srv6.srv6.edit_config"
        )
        cls.mock_config_edit_config = patch(
            "ansible_collections.dellemc.enterprise_sonic.plugins.module_utils.network.sonic.config.srv6.srv6.edit_config"
        )
        cls.mock_utils_edit_config = patch(
            "ansible_collections.dellemc.enterprise_sonic.plugins.module_utils.network.sonic.utils.utils.edit_config"
        )
        cls.mock_get_interface_naming_mode = patch(
            "ansible_collections.dellemc.enterprise_sonic.plugins.module_utils.network.sonic.utils.utils.get_device_interface_naming_mode"
        )
        cls.fixture_data = cls.load_fixtures('sonic_srv6.yaml')

    def setUp(self):
        super(TestSonicSrv6Module, self).setUp()
        self.facts_edit_config = self.mock_facts_edit_config.start()
        self.config_edit_config = self.mock_config_edit_config.start()
        self.facts_edit_config.side_effect = self.facts_side_effect
        self.config_edit_config.side_effect = self.config_side_effect
        self.get_interface_naming_mode = self.mock_get_interface_naming_mode.start()
        self.get_interface_naming_mode.return_value = 'native'
        self.utils_edit_config = self.mock_utils_edit_config.start()
        self.utils_edit_config.side_effect = self.config_side_effect

    def tearDown(self):
        super(TestSonicSrv6Module, self).tearDown()
        self.mock_facts_edit_config.stop()
        self.mock_config_edit_config.stop()
        self.mock_get_interface_naming_mode.stop()
        self.mock_utils_edit_config.stop()

    def run_case(self, name, changed=True, ordered=True):
        set_module_args(self.fixture_data[name]['module_args'])
        self.initialize_facts_get_requests(self.fixture_data[name]['existing_srv6_config'])
        self.initialize_config_requests(self.fixture_data[name]['expected_config_requests'])
        result = self.execute_module(changed=changed)
        self.validate_config_requests(requests_sorted=ordered)
        return result

    def run_failed_case(self, name):
        set_module_args(self.fixture_data[name]['module_args'])
        self.initialize_facts_get_requests(self.fixture_data[name]['existing_srv6_config'])
        self.initialize_config_requests([])
        result = self.execute_module(failed=True)
        self.validate_config_requests()
        return result

    def test_sonic_srv6_merged_01(self):
        self.run_case('merged_01')

    def test_sonic_srv6_merged_02(self):
        self.run_case('merged_02')

    def test_sonic_srv6_merged_no_change(self):
        result = self.run_case('merged_no_change', changed=False)
        self.assertEqual(result['commands'], [])

    def test_sonic_srv6_merged_prefix_change_with_sids(self):
        result = self.run_failed_case('merged_prefix_change_with_sids')
        self.assertIn('Cannot change prefix of locator LOC1 while it has static SIDs', result['msg'])

    def test_sonic_srv6_merged_invalid_prefix(self):
        result = self.run_failed_case('merged_invalid_prefix')
        self.assertIn('Invalid IPv6 prefix', result['msg'])

    def test_sonic_srv6_replaced_01(self):
        self.run_case('replaced_01')

    def test_sonic_srv6_replaced_02(self):
        self.run_case('replaced_02')

    def test_sonic_srv6_overridden_01(self):
        self.run_case('overridden_01')

    def test_sonic_srv6_overridden_no_change(self):
        self.run_case('overridden_no_change', changed=False)

    def test_sonic_srv6_deleted_01(self):
        self.run_case('deleted_01')

    def test_sonic_srv6_deleted_all(self):
        self.run_case('deleted_all')

    def test_sonic_srv6_deleted_prefix_with_sids(self):
        result = self.run_failed_case('deleted_prefix_with_sids')
        self.assertIn('Cannot change prefix of locator LOC1', result['msg'])

    def test_sonic_srv6_deleted_no_config(self):
        self.run_case('deleted_no_config', changed=False)

    def test_sonic_srv6_replaced_01_check_mode(self):
        module_args = dict(self.fixture_data['replaced_01']['module_args'])
        module_args['_ansible_check_mode'] = True
        set_module_args(module_args)
        self.initialize_facts_get_requests(self.fixture_data['replaced_01']['existing_srv6_config'])
        self.initialize_config_requests([])
        result = self.execute_module(changed=True)
        self.validate_config_requests()
        self.assertEqual(result['after_generated'], {'locators': [
            {'name': 'LOC1', 'prefix': 'fc00:9::/32', 'format': 'usid_f3216',
             'static_sids': [{'prefix': 'fc00:9:1::/48', 'behavior': 'un', 'enable': True}]},
            {'name': 'LOC2', 'prefix': 'fc00:2::/32',
             'static_sids': [{'prefix': 'fc00:2:1::/48', 'behavior': 'end', 'flavor': 'none', 'enable': False}]}]})
