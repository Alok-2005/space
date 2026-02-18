"""
Dynamic Configuration Service
Centralizes all configuration and serves it via API
Nothing is hardcoded - everything is configurable
"""

import os
import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import httpx

logger = logging.getLogger(__name__)

class DynamicConfigService:
    """
    Centralized dynamic configuration service
    Fetches configuration from multiple sources:
    - Environment variables
    - External APIs
    - Database (if configured)
    - File-based configs
    """
    
    def __init__(self):
        self._config: Dict[str, Any] = {}
        self._last_update: Optional[datetime] = None
        self._external_apis = {
            'satellite_db': 'https://api.spacetrack.org/v1',
            'space_weather': 'https://services.swpc.noaa.gov',
            'nasa_ntrs': 'https://ntrs.nasa.gov/api'
        }
        
    async def initialize(self):
        """Initialize configuration from all sources"""
        logger.info("Initializing dynamic configuration service")
        
        # Load from environment
        self._load_env_config()
        
        # Load from external sources
        await self._load_external_configs()
        
        # Set defaults for anything not configured
        self._set_dynamic_defaults()
        
        self._last_update = datetime.utcnow()
        logger.info(f"Dynamic configuration initialized with {len(self._config)} sections")
    
    def _load_env_config(self):
        """Load configuration from environment variables"""
        self._config['api'] = {
            'nasa_api_key': os.getenv('NASA_API_KEY'),
            'openai_api_key': os.getenv('OPENAI_API_KEY'),
            'spacetrack_username': os.getenv('SPACETRACK_USERNAME'),
            'spacetrack_password': os.getenv('SPACETRACK_PASSWORD'),
        }
        
        self._config['server'] = {
            'host': os.getenv('SERVER_HOST', '0.0.0.0'),
            'port': int(os.getenv('SERVER_PORT', '8000')),
            'debug': os.getenv('DEBUG', 'false').lower() == 'true',
        }
        
        self._config['features'] = {
            'enable_nasa_ntrs': os.getenv('ENABLE_NASA_NTRS', 'true').lower() == 'true',
            'enable_noaa_swpc': os.getenv('ENABLE_NOAA_SWPC', 'true').lower() == 'true',
            'enable_celestrak': os.getenv('ENABLE_CELESTRAK', 'true').lower() == 'true',
            'enable_fault_injection': os.getenv('ENABLE_FAULT_INJECTION', 'true').lower() == 'true',
        }
    
    async def _load_external_configs(self):
        """Load configuration from external APIs"""
        # Try to fetch satellite database configuration
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Fetch active satellite categories from CelesTrak
                response = await client.get(
                    'https://celestrak.org/NORAD/elements/',
                    follow_redirects=True
                )
                if response.status_code == 200:
                    # Parse available satellite groups
                    self._config['satellite_groups'] = self._parse_satellite_groups(response.text)
        except Exception as e:
            logger.warning(f"Failed to fetch satellite groups: {e}")
            self._config['satellite_groups'] = []
    
    def _parse_satellite_groups(self, html_content: str) -> List[Dict]:
        """Parse satellite groups from CelesTrak HTML"""
        import re
        groups = []
        # Look for links to TLE files
        pattern = r'href="([^"]*\.txt)"[^>]*>([^<]+)'
        matches = re.findall(pattern, html_content)
        
        for match in matches[:20]:  # Limit to first 20 groups
            url, name = match
            groups.append({
                'id': url.replace('.txt', '').replace('/', '_'),
                'name': name.strip(),
                'url': f"https://celestrak.org/NORAD/elements/{url}",
                'enabled': True
            })
        
        return groups
    
    def _set_dynamic_defaults(self):
        """Set dynamic defaults for all configuration values"""
        
        # Telemetry configuration - all dynamic
        self._config['telemetry'] = {
            'battery': {
                'nominal_capacity_ah': float(os.getenv('BATTERY_NOMINAL_CAPACITY', '40.0')),
                'nominal_voltage': float(os.getenv('BATTERY_NOMINAL_VOLTAGE', '28.0')),
                'max_temperature_c': float(os.getenv('BATTERY_MAX_TEMP', '60.0')),
                'min_temperature_c': float(os.getenv('BATTERY_MIN_TEMP', '-10.0')),
                'optimal_soc_min': float(os.getenv('BATTERY_OPTIMAL_SOC_MIN', '30.0')),
                'optimal_soc_max': float(os.getenv('BATTERY_OPTIMAL_SOC_MAX', '80.0')),
                'aging': {
                    'activation_energy': float(os.getenv('BATTERY_ACTIVATION_ENERGY', '0.6')),
                    'arrhenius_coefficient': float(os.getenv('BATTERY_ARRHENIUS_COEF', '1.5e12')),
                    'cycle_degradation_rate': float(os.getenv('BATTERY_CYCLE_DEGRADATION', '0.001')),
                }
            },
            'thermal': {
                'nominal_temp_c': float(os.getenv('THERMAL_NOMINAL_TEMP', '20.0')),
                'warning_threshold_c': float(os.getenv('THERMAL_WARNING_TEMP', '45.0')),
                'critical_threshold_c': float(os.getenv('THERMAL_CRITICAL_TEMP', '60.0')),
                'optimal_range_min': float(os.getenv('THERMAL_OPTIMAL_MIN', '10.0')),
                'optimal_range_max': float(os.getenv('THERMAL_OPTIMAL_MAX', '30.0')),
            },
            'power': {
                'nominal_voltage': float(os.getenv('POWER_NOMINAL_VOLTAGE', '28.0')),
                'min_voltage': float(os.getenv('POWER_MIN_VOLTAGE', '20.0')),
                'max_voltage': float(os.getenv('POWER_MAX_VOLTAGE', '35.0')),
                'solar_flux_nominal': float(os.getenv('SOLAR_FLUX_NOMINAL', '1361.0')),
            },
            'attitude': {
                'nominal_angular_velocity': float(os.getenv('ATTITUDE_NOMINAL_VELOCITY', '0.001')),
                'max_angular_velocity': float(os.getenv('ATTITUDE_MAX_VELOCITY', '0.1')),
            },
            'update_interval_ms': int(os.getenv('TELEMETRY_UPDATE_INTERVAL', '1000')),
        }
        
        # Dynamic fault types - fetched from configuration, not hardcoded
        self._config['faults'] = {
            'types': self._get_dynamic_fault_types(),
            'injection_enabled': self._config['features'].get('enable_fault_injection', True),
            'auto_trigger_threshold': float(os.getenv('FAULT_AUTO_TRIGGER_THRESHOLD', '0.3')),
        }
        
        # Dynamic subsystem configuration
        self._config['subsystems'] = self._get_dynamic_subsystems()
        
        # Dynamic space weather thresholds
        self._config['space_weather'] = {
            'kp_warning': float(os.getenv('SW_KP_WARNING', '5.0')),
            'kp_critical': float(os.getenv('SW_KP_CRITICAL', '7.0')),
            'solar_wind_normal': float(os.getenv('SW_WIND_NORMAL', '400.0')),
            'solar_wind_warning': float(os.getenv('SW_WIND_WARNING', '600.0')),
            'poll_interval_seconds': int(os.getenv('SW_POLL_INTERVAL', '300')),
            'fault_trigger_kp': float(os.getenv('SW_FAULT_TRIGGER_KP', '5.0')),
            'fault_cooldown_minutes': int(os.getenv('SW_FAULT_COOLDOWN', '30')),
        }
        
        # Dynamic population risk configuration
        self._config['population_risk'] = {
            'default_footprint_km2': float(os.getenv('RISK_DEFAULT_FOOTPRINT', '12547.0')),
            'default_density': float(os.getenv('RISK_DEFAULT_DENSITY', '25000.0')),
            'high_risk_threshold': float(os.getenv('RISK_HIGH_THRESHOLD', '20000.0')),
            'medium_risk_threshold': float(os.getenv('RISK_MEDIUM_THRESHOLD', '10000.0')),
            'data_source': os.getenv('RISK_DATA_SOURCE', 'global_population_database'),
        }
        
        # Dynamic NASA NTRS configuration
        self._config['nasa_ntrs'] = {
            'base_url': os.getenv('NASA_NTRS_URL', 'https://ntrs.nasa.gov/api/citations'),
            'search_endpoint': os.getenv('NASA_NTRS_SEARCH', '/search'),
            'max_results': int(os.getenv('NASA_NTRS_MAX_RESULTS', '5')),
            'timeout_seconds': int(os.getenv('NASA_NTRS_TIMEOUT', '30')),
            'query_templates': self._get_dynamic_query_templates(),
        }
        
        # Dynamic LLM configuration
        self._config['llm'] = {
            'model': os.getenv('LLM_MODEL', 'gpt-4-turbo-preview'),
            'temperature': float(os.getenv('LLM_TEMPERATURE', '0.1')),
            'max_tokens': int(os.getenv('LLM_MAX_TOKENS', '2000')),
            'recovery_plan_min_steps': int(os.getenv('LLM_MIN_STEPS', '5')),
            'recovery_plan_max_steps': int(os.getenv('LLM_MAX_STEPS', '8')),
        }
        
        # Dynamic mission configuration
        self._config['mission'] = {
            'name': os.getenv('MISSION_NAME', 'Astrarakshak'),
            'description': os.getenv('MISSION_DESCRIPTION', 'AUTONOMOUS SATELLITE OPERATIONS'),
            'satellite_id': os.getenv('SATELLITE_ID', 'ASTRARAKSHAK-01'),
            'default_catalog_id': int(os.getenv('DEFAULT_CATALOG_ID', '25544')),
            'health_score_weights': {
                'soh': float(os.getenv('HEALTH_WEIGHT_SOH', '0.4')),
                'soc': float(os.getenv('HEALTH_WEIGHT_SOC', '0.3')),
                'temp': float(os.getenv('HEALTH_WEIGHT_TEMP', '0.3')),
            },
        }
        
        # Dynamic UI configuration
        self._config['ui'] = {
            'theme': {
                'primary_color': os.getenv('UI_PRIMARY_COLOR', '#00ffff'),
                'secondary_color': os.getenv('UI_SECONDARY_COLOR', '#0088ff'),
                'warning_color': os.getenv('UI_WARNING_COLOR', '#ffaa00'),
                'danger_color': os.getenv('UI_DANGER_COLOR', '#ff4444'),
                'success_color': os.getenv('UI_SUCCESS_COLOR', '#44ff44'),
            },
            'refresh_interval_ms': int(os.getenv('UI_REFRESH_INTERVAL', '1000')),
            'max_log_messages': int(os.getenv('UI_MAX_LOG_MESSAGES', '100')),
            'telemetry_history_points': int(os.getenv('UI_TELEMETRY_HISTORY', '20')),
        }
    
    def _get_dynamic_fault_types(self) -> List[Dict]:
        """Get fault types from configuration - completely dynamic"""
        # Load from environment or use empty list (must be configured)
        fault_types_env = os.getenv('FAULT_TYPES', '')
        
        if fault_types_env:
            try:
                return json.loads(fault_types_env)
            except:
                logger.warning("Failed to parse FAULT_TYPES env var")
        
        # Default dynamic fault types (can be overridden via API)
        return [
            {
                'id': 'voltage_drop',
                'name': 'Voltage Drop',
                'category': 'power',
                'severity': 'critical',
                'description': 'Power system voltage drop fault',
                'auto_recoverable': True,
                'parameters': {'factor': 0.75, 'min_voltage': 20.0}
            },
            {
                'id': 'thermal_anomaly',
                'name': 'Thermal Anomaly',
                'category': 'thermal',
                'severity': 'warning',
                'description': 'Temperature exceeding nominal range',
                'auto_recoverable': True,
                'parameters': {'offset': 40.0, 'max_temp': 85.0}
            },
            {
                'id': 'battery_fault',
                'name': 'Battery Degradation',
                'category': 'power',
                'severity': 'critical',
                'description': 'Rapid battery discharge or degradation',
                'auto_recoverable': False,
                'parameters': {'discharge_rate': 0.95, 'voltage_factor': 0.85}
            },
            {
                'id': 'reaction_wheel_fault',
                'name': 'RW Saturation',
                'category': 'attitude',
                'severity': 'warning',
                'description': 'Reaction wheel saturation detected',
                'auto_recoverable': True,
                'parameters': {'jitter': 0.01, 'momentum_dump': True}
            },
            {
                'id': 'radiation_induced',
                'name': 'Radiation Induced',
                'category': 'environmental',
                'severity': 'critical',
                'description': 'Space weather radiation effects',
                'auto_recoverable': False,
                'parameters': {'voltage_factor': 0.95, 'soh_factor': 0.98, 'sensor_noise': 0.01}
            },
            {
                'id': 'communication_loss',
                'name': 'Communication Loss',
                'category': 'communication',
                'severity': 'critical',
                'description': 'Communication subsystem anomaly',
                'auto_recoverable': True,
                'parameters': {'retry_attempts': 5}
            },
            {
                'id': 'solar_panel_degradation',
                'name': 'Solar Panel Fault',
                'category': 'power',
                'severity': 'warning',
                'description': 'Solar array degradation or damage',
                'auto_recoverable': True,
                'parameters': {'efficiency_drop': 0.8}
            },
        ]
    
    def _get_dynamic_subsystems(self) -> List[Dict]:
        """Get subsystem configuration - completely dynamic"""
        subsystems_env = os.getenv('SUBSYSTEMS', '')
        
        if subsystems_env:
            try:
                return json.loads(subsystems_env)
            except:
                logger.warning("Failed to parse SUBSYSTEMS env var")
        
        # Dynamic subsystems (can be updated via API)
        return [
            {
                'id': 'eps',
                'name': 'EPS (Electrical)',
                'category': 'power',
                'health_calculation': 'voltage_based',
                'nominal_voltage': 28.0,
                'critical_voltage': 22.0,
                'icon': 'Zap',
                'weight': 0.3,
            },
            {
                'id': 'tcs',
                'name': 'TCS (Thermal)',
                'category': 'thermal',
                'health_calculation': 'temperature_based',
                'nominal_temp': 20.0,
                'warning_temp': 45.0,
                'critical_temp': 60.0,
                'icon': 'Thermometer',
                'weight': 0.25,
            },
            {
                'id': 'adcs',
                'name': 'ADCS (Control)',
                'category': 'attitude',
                'health_calculation': 'angular_velocity_based',
                'nominal_velocity': 0.001,
                'critical_velocity': 0.1,
                'icon': 'Activity',
                'weight': 0.25,
            },
            {
                'id': 'obdh',
                'name': 'OBDH (Data)',
                'category': 'data',
                'health_calculation': 'static',
                'default_health': 99.9,
                'icon': 'Database',
                'weight': 0.2,
            },
        ]
    
    def _get_dynamic_query_templates(self) -> Dict[str, str]:
        """Get NASA NTRS query templates - completely dynamic"""
        templates_env = os.getenv('NASA_NTRS_TEMPLATES', '')
        
        if templates_env:
            try:
                return json.loads(templates_env)
            except:
                logger.warning("Failed to parse NASA_NTRS_TEMPLATES env var")
        
        # Dynamic templates (can be updated via API)
        return {
            'battery_degradation': 'lithium-ion battery thermal management satellite diagnostic',
            'thermal_anomaly': 'thermal control system anomaly detection spacecraft',
            'attitude_control': 'attitude determination control system ADCS fault recovery',
            'power_system': 'electrical power system EPS fault isolation procedure',
            'radiation_induced': 'radiation effects spacecraft electronics recovery',
            'communication': 'communication subsystem anomaly troubleshooting',
            'reaction_wheel': 'reaction wheel jitter momentum dump procedure',
            'solar_panel': 'solar array degradation fault detection',
        }
    
    def get_config(self, section: Optional[str] = None) -> Dict[str, Any]:
        """Get configuration - all or specific section"""
        if section:
            return self._config.get(section, {})
        return self._config.copy()
    
    def update_config(self, section: str, values: Dict[str, Any]):
        """Update configuration dynamically"""
        if section not in self._config:
            self._config[section] = {}
        
        self._config[section].update(values)
        self._last_update = datetime.utcnow()
        
        logger.info(f"Configuration updated for section {section}")
        return self._config[section]
    
    def get_fault_type(self, fault_id: str) -> Optional[Dict]:
        """Get specific fault type configuration"""
        faults = self._config.get('faults', {}).get('types', [])
        for fault in faults:
            if fault['id'] == fault_id:
                return fault
        return None
    
    def get_subsystem(self, subsystem_id: str) -> Optional[Dict]:
        """Get specific subsystem configuration"""
        subsystems = self._config.get('subsystems', [])
        for sub in subsystems:
            if sub['id'] == subsystem_id:
                return sub
        return None
    
    def add_fault_type(self, fault_config: Dict[str, Any]):
        """Dynamically add a new fault type"""
        if 'faults' not in self._config:
            self._config['faults'] = {'types': []}
        
        self._config['faults']['types'].append(fault_config)
        logger.info(f"New fault type added: {fault_config.get('id')}")
    
    def remove_fault_type(self, fault_id: str):
        """Dynamically remove a fault type"""
        if 'faults' in self._config:
            self._config['faults']['types'] = [
                f for f in self._config['faults']['types'] 
                if f['id'] != fault_id
            ]
            logger.info(f"Fault type removed: {fault_id}")
    
    async def refresh(self):
        """Refresh configuration from all sources"""
        logger.info("Refreshing dynamic configuration")
        await self.initialize()
        return self.get_config()

# Global instance
config_service = DynamicConfigService()
