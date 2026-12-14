from __future__ import absolute_import, division, print_function

__metaclass__ = type

from ansible_collections.dellemc.enterprise_sonic.tests.unit.compat.mock import (
    patch,
)
from ansible_collections.dellemc.enterprise_sonic.plugins.modules import (
    sonic_bgp_neighbors,
)
from ansible_collections.dellemc.enterprise_sonic.tests.unit.modules.utils import (
    set_module_args,
)
from .sonic_module import TestSonicModule


class TestSonicBgpNeighborsModule(TestSonicModule):
    module = sonic_bgp_neighbors

    @classmethod
    def setUpClass(cls):
        cls.mock_config_edit_config = patch(
            "ansible_collections.dellemc.enterprise_sonic.plugins.module_utils.network.sonic.config.bgp_neighbors.bgp_neighbors.edit_config"
        )
        cls.mock_utils_edit_config = patch(
            "ansible_collections.dellemc.enterprise_sonic.plugins.module_utils.network.sonic.utils.bgp_utils.edit_config"
        )
        cls.mock_get_interface_naming_mode = patch(
            "ansible_collections.dellemc.enterprise_sonic.plugins.module_utils.network.sonic.utils.utils.get_device_interface_naming_mode"
        )
        cls.fixture_data = cls.load_fixtures('sonic_bgp_neighbors.yaml')

    def setUp(self):
        super(TestSonicBgpNeighborsModule, self).setUp()
        self.config_edit_config = self.mock_config_edit_config.start()
        self.config_edit_config.side_effect = self.config_side_effect
        self.utils_edit_config = self.mock_utils_edit_config.start()
        self.utils_edit_config.side_effect = self.facts_side_effect
        self.get_interface_naming_mode = self.mock_get_interface_naming_mode.start()
        self.get_interface_naming_mode.return_value = 'standard'

    def tearDown(self):
        super(TestSonicBgpNeighborsModule, self).tearDown()
        self.mock_config_edit_config.stop()
        self.mock_utils_edit_config.stop()
        self.mock_get_interface_naming_mode.stop()

    def test_sonic_bgp_neighbors_merged_01(self):
        set_module_args(self.fixture_data['merged_01']['module_args'])
        self.initialize_facts_get_requests(self.fixture_data['merged_01']['existing_bgp_config'])
        self.initialize_config_requests(self.fixture_data['merged_01']['expected_config_requests'])
        result = self.execute_module(changed=True)
        self.validate_config_requests()

    # Merge test when neighbor and peer-group are already present in existing config
    def test_sonic_bgp_neighbors_merged_02(self):
        set_module_args(self.fixture_data['merged_02']['module_args'])
        self.initialize_facts_get_requests(self.fixture_data['merged_02']['existing_bgp_config'])
        self.initialize_config_requests(self.fixture_data['merged_02']['expected_config_requests'])
        result = self.execute_module(changed=True)
        self.validate_config_requests()

    def test_sonic_bgp_neighbors_merged_03(self):
        set_module_args(self.fixture_data['merged_03']['module_args'])
        self.initialize_facts_get_requests(self.fixture_data['merged_03']['existing_bgp_config'])
        self.initialize_config_requests(self.fixture_data['merged_03']['expected_config_requests'])
        result = self.execute_module(changed=True)
        self.validate_config_requests()

    def test_sonic_bgp_neighbors_deleted_01(self):
        set_module_args(self.fixture_data['deleted_01']['module_args'])
        self.initialize_facts_get_requests(self.fixture_data['deleted_01']['existing_bgp_config'])
        self.initialize_config_requests(self.fixture_data['deleted_01']['expected_config_requests'])
        result = self.execute_module(changed=True)
        self.validate_config_requests()

    def test_sonic_bgp_neighbors_deleted_02(self):
        set_module_args(self.fixture_data['deleted_02']['module_args'])
        self.initialize_facts_get_requests(self.fixture_data['deleted_02']['existing_bgp_config'])
        self.initialize_config_requests(self.fixture_data['deleted_02']['expected_config_requests'])
        result = self.execute_module(changed=True)
        self.validate_config_requests()

    def test_sonic_bgp_neighbors_deleted_03(self):
        set_module_args(self.fixture_data['deleted_03']['module_args'])
        self.initialize_facts_get_requests(self.fixture_data['deleted_03']['existing_bgp_config'])
        self.initialize_config_requests(self.fixture_data['deleted_03']['expected_config_requests'])
        result = self.execute_module(changed=True)
        self.validate_config_requests()

    def test_sonic_bgp_neighbors_replaced_01(self):
        set_module_args(self.fixture_data['replaced_01']['module_args'])
        self.initialize_facts_get_requests(self.fixture_data['replaced_01']['existing_bgp_config'])
        self.initialize_config_requests(self.fixture_data['replaced_01']['expected_config_requests'])
        result = self.execute_module(changed=True)
        self.validate_config_requests()

    def test_sonic_bgp_neighbors_replaced_02(self):
        set_module_args(self.fixture_data['replaced_02']['module_args'])
        self.initialize_facts_get_requests(self.fixture_data['replaced_02']['existing_bgp_config'])
        self.initialize_config_requests(self.fixture_data['replaced_02']['expected_config_requests'])
        result = self.execute_module(changed=True)
        self.validate_config_requests()

    def test_sonic_bgp_neighbors_overridden_01(self):
        set_module_args(self.fixture_data['overridden_01']['module_args'])
        self.initialize_facts_get_requests(self.fixture_data['overridden_01']['existing_bgp_config'])
        self.initialize_config_requests(self.fixture_data['overridden_01']['expected_config_requests'])
        result = self.execute_module(changed=True)
        self.validate_config_requests()

    def test_sonic_bgp_neighbors_overridden_02(self):
        set_module_args(self.fixture_data['overridden_02']['module_args'])
        self.initialize_facts_get_requests(self.fixture_data['overridden_02']['existing_bgp_config'])
        self.initialize_config_requests(self.fixture_data['overridden_02']['expected_config_requests'])
        result = self.execute_module(changed=True)
        self.validate_config_requests()

    def test_sonic_bgp_neighbors_pg_route_map_add_paths_merged(self):
        set_module_args(self.fixture_data['pg_route_map_add_paths_merged']['module_args'])
        self.initialize_facts_get_requests(self.fixture_data['pg_route_map_add_paths_merged']['existing_bgp_config'])
        self.initialize_config_requests(self.fixture_data['pg_route_map_add_paths_merged']['expected_config_requests'])
        result = self.execute_module(changed=True)
        self.validate_config_requests()

    def test_sonic_bgp_neighbors_pg_route_map_add_paths_deleted(self):
        set_module_args(self.fixture_data['pg_route_map_add_paths_deleted']['module_args'])
        self.initialize_facts_get_requests(self.fixture_data['pg_route_map_add_paths_deleted']['existing_bgp_config'])
        self.initialize_config_requests(self.fixture_data['pg_route_map_add_paths_deleted']['expected_config_requests'])
        result = self.execute_module(changed=True)
        self.validate_config_requests()

    def test_sonic_bgp_neighbors_pg_route_map_add_paths_replaced(self):
        set_module_args(self.fixture_data['pg_route_map_add_paths_replaced']['module_args'])
        self.initialize_facts_get_requests(self.fixture_data['pg_route_map_add_paths_replaced']['existing_bgp_config'])
        self.initialize_config_requests(self.fixture_data['pg_route_map_add_paths_replaced']['expected_config_requests'])
        result = self.execute_module(changed=True)
        self.validate_config_requests()

    def test_sonic_bgp_neighbors_pg_route_map_add_paths_merged_no_change(self):
        set_module_args(self.fixture_data['pg_route_map_add_paths_merged_no_change']['module_args'])
        self.initialize_facts_get_requests(self.fixture_data['pg_route_map_add_paths_merged_no_change']['existing_bgp_config'])
        self.initialize_config_requests(self.fixture_data['pg_route_map_add_paths_merged_no_change']['expected_config_requests'])
        result = self.execute_module(changed=False)
        self.validate_config_requests()

    def test_sonic_bgp_neighbors_pg_af_deleted_nothing_matches(self):
        set_module_args(self.fixture_data['pg_af_deleted_nothing_matches']['module_args'])
        self.initialize_facts_get_requests(self.fixture_data['pg_af_deleted_nothing_matches']['existing_bgp_config'])
        self.initialize_config_requests(self.fixture_data['pg_af_deleted_nothing_matches']['expected_config_requests'])
        result = self.execute_module(changed=False)
        self.validate_config_requests()

    def test_sonic_bgp_neighbors_pg_route_map_add_paths_deleted_check_mode(self):
        module_args = dict(self.fixture_data['pg_route_map_add_paths_deleted']['module_args'])
        module_args['_ansible_check_mode'] = True
        set_module_args(module_args)
        self.initialize_facts_get_requests(self.fixture_data['pg_route_map_add_paths_deleted']['existing_bgp_config'])
        self.initialize_config_requests([])
        result = self.execute_module(changed=True)
        afis = result['after_generated'][0]['peer_group'][0]['address_family']['afis']
        self.assertEqual(afis[0]['route_map'], [{'direction': 'in', 'name': 'in_rm'}])
        self.assertNotIn('tx_add_paths', afis[0])
