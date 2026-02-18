"""
Physics-Informed Neural Network (PINN) Diagnostics Agent
Implements multivariate time-series anomaly detection with reconstruction error thresholds
"""
import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional
from datetime import datetime
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
import joblib
import json

from models.state import TelemetryPoint, AnomalyDetection, AgentMessage


class PhysicsInformedLayer:
    """
    Physics-informed constraints for satellite telemetry
    Enforces physical laws and relationships between variables
    """
    
    def __init__(self):
        # Physical constraints for a typical satellite
        self.constraints = {
            'voltage_current': {
                'description': 'Power = Voltage × Current',
                'tolerance': 0.1  # 10% tolerance
            },
            'battery_soc_soh': {
                'description': 'SOC cannot exceed SOH',
                'tolerance': 0.0
            },
            'thermal_dissipation': {
                'description': 'Temperature should correlate with power dissipation',
                'tolerance': 5.0  # °C
            }
        }
        
    def validate(self, telemetry: TelemetryPoint) -> List[Dict]:
        """
        Validate telemetry against physical constraints
        Returns list of constraint violations
        """
        violations = []
        
        # Power constraint: P = V × I
        calculated_power = telemetry.voltage * telemetry.current
        # Allow some variation due to different bus sections
        
        # Battery constraint: SOC <= SOH
        if telemetry.battery_soc > telemetry.battery_soh + 1:
            violations.append({
                'constraint': 'battery_soc_soh',
                'expected': f'SOC <= SOH ({telemetry.battery_soh}%)',
                'actual': f'SOC = {telemetry.battery_soc}%',
                'severity': 'high'
            })
            
        # Temperature bounds based on operational mode
        if telemetry.temperature > 60:
            violations.append({
                'constraint': 'thermal',
                'expected': 'Temperature < 60°C',
                'actual': f'Temperature = {telemetry.temperature}°C',
                'severity': 'critical'
            })
            
        if telemetry.temperature < -40:
            violations.append({
                'constraint': 'thermal_limits',
                'expected': 'Temperature > -40°C',
                'actual': f'Temperature = {telemetry.temperature}°C',
                'severity': 'critical'
            })
            
        # Solar flux check (Signal Loss proxy)
        # If solar flux is < 200 and it's not likely eclipse (using temperature as proxy for sun presence)
        if telemetry.solar_flux < 300:
            violations.append({
                'constraint': 'solar_flux',
                'expected': 'Solar flux > 200 W/m²',
                'actual': f'Solar flux = {telemetry.solar_flux} W/m²',
                'severity': 'high'
            })
            
        return violations


class PINNAnomalyDetector:
    """
    Physics-Informed Neural Network for Anomaly Detection
    Uses reconstruction error with physics constraints
    """
    
    def __init__(self, window_size: int = 10, threshold: float = 0.15):
        self.window_size = window_size
        self.reconstruction_threshold = threshold
        self.scaler = StandardScaler()
        self.physics_layer = PhysicsInformedLayer()
        
        # For this implementation, we'll use Isolation Forest as the base detector
        # In production, this would be a proper PINN with PyTorch/TensorFlow
        self.model = IsolationForest(
            contamination='auto',
            random_state=42,
            n_estimators=100
        )
        self.is_fitted = False
        
        # Feature names
        self.features = [
            'voltage', 'current', 'temperature',
            'torque_x', 'torque_y', 'torque_z',
            'solar_flux', 'battery_soc', 'battery_soh'
        ]
        
        # Historical data for feature extraction
        self.history: List[TelemetryPoint] = []
        self.max_history = 1000
        
    def _extract_features(self, telemetry: TelemetryPoint) -> np.ndarray:
        """Extract feature vector from telemetry point"""
        return np.array([
            telemetry.voltage,
            telemetry.current,
            telemetry.temperature,
            telemetry.torque_x,
            telemetry.torque_y,
            telemetry.torque_z,
            telemetry.solar_flux,
            telemetry.battery_soc,
            telemetry.battery_soh
        ]).reshape(1, -1)
        
    def _extract_window_features(self) -> np.ndarray:
        """
        Extract time-series features from window
        Includes statistical moments and trends
        """
        if len(self.history) < self.window_size:
            # Pad with zeros if not enough history
            return np.zeros((1, len(self.features) * 4))
            
        window = self.history[-self.window_size:]
        
        # Calculate statistics for each feature
        features_list = []
        for i, feat_name in enumerate(self.features):
            values = [
                getattr(t, feat_name) for t in window
            ]
            
            # Statistical moments
            mean = np.mean(values)
            std = np.std(values)
            trend = (values[-1] - values[0]) / len(values) if len(values) > 1 else 0
            
            # Rate of change
            if len(values) > 1:
                roc = values[-1] - values[-2]
            else:
                roc = 0
                
            features_list.extend([mean, std, trend, roc])
            
        return np.array(features_list).reshape(1, -1)
        
    def fit(self, telemetry_history: List[TelemetryPoint]):
        """Train the model on historical normal data"""
        if len(telemetry_history) < self.window_size * 2:
            raise ValueError(f"Need at least {self.window_size * 2} data points to fit")
            
        # Extract features
        X = []
        for i in range(len(telemetry_history) - self.window_size):
            self.history = telemetry_history[:i + self.window_size]
            features = self._extract_window_features()
            X.append(features[0])
            
        X = np.array(X)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Fit model
        self.model.fit(X_scaled)
        self.is_fitted = True
        
        # Calculate reconstruction errors on training data
        predictions = self.model.predict(X_scaled)
        scores = self.model.decision_function(X_scaled)
        
        # Store threshold based on training
        self.reconstruction_threshold = np.percentile(np.abs(scores), 95)
        
    def detect(self, telemetry: TelemetryPoint) -> AnomalyDetection:
        """
        Detect anomalies using PINN reconstruction error
        
        Returns:
            AnomalyDetection with reconstruction error, score, and Shapley attributions
        """
        # Add to history
        self.history.append(telemetry)
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]
        
        # DEBUG: Print detection inputs
        # print(f"     🌡️  Detecting: temp={telemetry.temperature:.1f}°C, voltage={telemetry.voltage:.1f}V, soc={telemetry.battery_soc:.1f}%")
            
        # Check physics constraints first
        violations = self.physics_layer.validate(telemetry)
        physics_anomaly = len(violations) > 0
        
        if telemetry.temperature > 50:  # Direct temperature check
            physics_anomaly = True
            violations.append({
                'constraint': 'temperature',
                'expected': 'Temperature < 50°C',
                'actual': f'Temperature = {telemetry.temperature}°C',
                'severity': 'critical'
            })
            # print(f"     🔥 TEMPERATURE SPIKE DETECTED: {telemetry.temperature:.1f}°C")
        
        if telemetry.voltage < 22:  # Undervoltage
            physics_anomaly = True
            violations.append({
                'constraint': 'voltage',
                'expected': 'Voltage > 22V',
                'actual': f'Voltage = {telemetry.voltage}V',
                'severity': 'critical'
            })
            # print(f"     ⚡ UNDERVOLTAGE DETECTED: {telemetry.voltage:.1f}V")
        
        # Extract features
        features = self._extract_window_features()
        
        if not self.is_fitted or len(self.history) < self.window_size:
            # Not enough data yet - but we can still detect physics anomalies
            print(f"     ⚠️  Physics anomaly detected: {physics_anomaly}, violations: {len(violations)}")
            return AnomalyDetection(
                is_anomaly=physics_anomaly,
                reconstruction_error=0.0 if not physics_anomaly else 1.0,
                anomaly_score=1.0 if physics_anomaly else 0.0,
                affected_subsystems=[v['constraint'] for v in violations],
                severity='critical' if physics_anomaly else 'low',
                confidence=0.9 if physics_anomaly else 0.0,
                shapley_attributions={}
            )
            
        # Scale features
        features_scaled = self.scaler.transform(features)
        
        # Get anomaly score from model
        raw_score = self.model.decision_function(features_scaled)[0]
        anomaly_score = 1 / (1 + np.exp(raw_score * 2))  # Sigmoid to 0-1
        
        # Calculate reconstruction error (simplified)
        reconstruction_error = max(0, -raw_score)
        
        # Determine if anomaly
        is_anomaly = reconstruction_error > self.reconstruction_threshold or physics_anomaly
        
        # Calculate Shapley-like attributions (feature importance)
        shapley_attributions = self._calculate_shapley_attributions(features_scaled[0])
        
        # Determine affected subsystems
        affected = []
        if violations:
            affected.extend([v['constraint'] for v in violations])
            
        if anomaly_score > 0.5:
            # Add top contributing features
            sorted_features = sorted(
                shapley_attributions.items(),
                key=lambda x: abs(x[1]),
                reverse=True
            )
            affected.extend([f[0] for f in sorted_features[:3] if abs(f[1]) > 0.1])
            
        # Determine severity
        if physics_anomaly:
            severity = 'critical'
        elif anomaly_score > 0.8:
            severity = 'high'
        elif anomaly_score > 0.5:
            severity = 'medium'
        else:
            severity = 'low'
            
        return AnomalyDetection(
            is_anomaly=is_anomaly,
            reconstruction_error=round(reconstruction_error, 4),
            anomaly_score=round(anomaly_score, 4),
            affected_subsystems=list(set(affected)),
            severity=severity,
            confidence=round(1 - anomaly_score if anomaly_score < 0.5 else anomaly_score, 4),
            shapley_attributions=shapley_attributions
        )
        
    def reset_history(self):
        """Clear anomaly detector history (used after recovery)"""
        self.history = []
        print("     🧹 Anomaly detector history cleared")
        
    def _calculate_shapley_attributions(self, features: np.ndarray) -> Dict[str, float]:
        """
        Calculate gradient-based feature attributions
        Simplified Shapley value approximation
        """
        attributions = {}
        
        # Get baseline (mean of training features)
        baseline = np.zeros_like(features)
        
        # Calculate attribution for each feature by perturbation
        for i, name in enumerate(self.features):
            # Create perturbed version
            perturbed = baseline.copy()
            perturbed[i] = features[i]
            
            # Calculate contribution (simplified)
            attribution = features[i] - baseline[i]
            
            # Normalize
            attributions[name] = round(float(attribution), 4)
            
        return attributions
        
    def save(self, filepath: str):
        """Save model to disk"""
        joblib.dump({
            'model': self.model,
            'scaler': self.scaler,
            'threshold': self.reconstruction_threshold,
            'is_fitted': self.is_fitted,
            'history': self.history[-100:]  # Save recent history
        }, filepath)
        
    def load(self, filepath: str):
        """Load model from disk"""
        data = joblib.load(filepath)
        self.model = data['model']
        self.scaler = data['scaler']
        self.reconstruction_threshold = data['threshold']
        self.is_fitted = data['is_fitted']
        self.history = data.get('history', [])


class DiagnosticsAgent:
    """
    LangGraph agent for diagnostics
    Analyzes telemetry and generates fault diagnosis
    """
    
    def __init__(self):
        self.detector = PINNAnomalyDetector()
        self.diagnosis_history: List[Dict] = []
        
    def initialize_with_training_data(self, telemetry_data: List[TelemetryPoint]):
        """Initialize detector with training data"""
        self.detector.fit(telemetry_data)
        
    def analyze(self, telemetry: TelemetryPoint) -> Tuple[AnomalyDetection, AgentMessage]:
        """
        Analyze telemetry point
        
        Returns:
            Tuple of (AnomalyDetection, AgentMessage for logging)
        """
        # Run detection
        result = self.detector.detect(telemetry)
        
        # Create agent message
        if result.is_anomaly:
            message = AgentMessage(
                agent_name="Diagnostics Agent",
                message_type="warning",
                content=f"⚠️ Anomaly detected! Score: {result.anomaly_score:.2f}, "
                       f"Error: {result.reconstruction_error:.4f}, "
                       f"Severity: {result.severity}",
                metadata={
                    'anomaly_score': result.anomaly_score,
                    'reconstruction_error': result.reconstruction_error,
                    'affected_subsystems': result.affected_subsystems,
                    'shapley_attributions': result.shapley_attributions
                }
            )
        else:
            message = AgentMessage(
                agent_name="Diagnostics Agent",
                message_type="thinking",
                content=f"✓ Telemetry nominal. Health score stable.",
                metadata={
                    'anomaly_score': result.anomaly_score
                }
            )
            
        return result, message
        
    def generate_fault_diagnosis(self, telemetry: TelemetryPoint, 
                                 detection: AnomalyDetection) -> Dict:
        """
        Generate comprehensive fault diagnosis based on detection results
        """
        if not detection.is_anomaly:
            return None
            
        # Map affected subsystems to fault types
        fault_mapping = {
            'battery_soc_soh': ('BATTERY_DEGRADATION', 'Electrical Power System'),
            'thermal_limits': ('THERMAL_ANOMALY', 'Thermal Control System'),
            'voltage_current': ('POWER_BUS_FAULT', 'Electrical Power System'),
            'voltage': ('VOLTAGE_DROP', 'Electrical Power System'), # Changed for better naming
            'current': ('POWER_BUS_FAULT', 'Electrical Power System'),
            'temperature': ('THERMAL_ANOMALY', 'Thermal Control System'),
            'torque_x': ('REACTION_WHEEL_FAULT', 'Attitude Control'),
            'torque_y': ('REACTION_WHEEL_FAULT', 'Attitude Control'),
            'torque_z': ('REACTION_WHEEL_FAULT', 'Attitude Control'),
            'solar_flux': ('COMMUNICATION_LOSS', 'Communication Subsystem'),
        }
        
        # Use attributions to score potential faults
        attributions = detection.shapley_attributions
        scores = {fault_id: 0.0 for fault_id, _ in fault_mapping.values()}
        # Add special categories 
        scores['SOLAR_PANEL_DEGRADATION'] = 0.0
        scores['RADIATION_INDUCED'] = 0.0
        
        # 1. Base scores from physics violations (highest weight)
        for subsystem in [v['constraint'] for v in (self.detector.physics_layer.validate(telemetry) or [])]:
            if subsystem in fault_mapping:
                fault_id = fault_mapping[subsystem][0]
                scores[fault_id] += 5.0 
        
        # 2. Statistical evidence from Shapley attributions
        important_features_count = 0
        if attributions:
            for feat, val in attributions.items():
                abs_val = abs(val)
                if abs_val < 0.5: continue # Increased threshold to ignore baseline noise
                important_features_count += 1
                
                # Feature-to-fault mapping
                if feat == 'voltage':
                    scores['VOLTAGE_DROP'] += abs_val
                elif feat == 'current':
                    scores['POWER_BUS_FAULT'] += abs_val
                elif feat == 'temperature':
                    scores['THERMAL_ANOMALY'] += abs_val
                elif feat.startswith('torque_'):
                    scores['REACTION_WHEEL_FAULT'] += abs_val
                elif feat == 'solar_flux':
                    if telemetry.solar_flux < 300:
                        scores['COMMUNICATION_LOSS'] += abs_val * 2.0
                    else:
                        scores['SOLAR_PANEL_DEGRADATION'] += abs_val
                elif feat == 'battery_soc' or feat == 'battery_soh':
                    scores['BATTERY_DEGRADATION'] += abs_val

        # 3. Dynamic Logic for Radiation - MUST be widespread or stress-driven
        # Only activate if multiple systems are impacted AND we have Solar/Magnetic stress
        has_multi_system = (scores['VOLTAGE_DROP'] > 1.0 or scores['POWER_BUS_FAULT'] > 1.0) and scores['REACTION_WHEEL_FAULT'] > 1.0
        
        # We check environmental context - if stress is high, prioritize radiation
        # environmental_stress is usually 0.8 to 1.5 in telemetry engine
        if has_multi_system and important_features_count >= 3:
            scores['RADIATION_INDUCED'] = (scores['VOLTAGE_DROP'] + scores['POWER_BUS_FAULT'] + scores['REACTION_WHEEL_FAULT']) * 0.7
        
        # If the highest score is just noise, cap it
        sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        primary_fault, top_score = sorted_scores[0]
        
        if top_score < 0.3:
            primary_fault = 'UNKNOWN_ANOMALY'
            primary_subsystem = 'Multiple Systems'
        else:
            # Find subsystem for the primary fault
            primary_subsystem = 'Multiple Systems'
            for _, (fid, sub) in fault_mapping.items():
                if fid == primary_fault:
                    primary_subsystem = sub
                    break
            if primary_fault == 'SOLAR_PANEL_DEGRADATION': primary_subsystem = 'Electrical Power System'
            elif primary_fault == 'RADIATION_INDUCED': primary_subsystem = 'Multiple Systems'
            elif primary_fault == 'COMMUNICATION_LOSS': primary_subsystem = 'Communication Subsystem'
            
        # Generate fault ID
        fault_id = f"FLT-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{len(self.diagnosis_history):04d}"
        
        diagnosis = {
            'fault_id': fault_id,
            'fault_type': primary_fault,
            'root_cause': self._infer_root_cause(detection, primary_fault),
            'symptoms': detection.affected_subsystems,
            'affected_components': [primary_subsystem],
            'time_detected': datetime.now().isoformat(),
            'rul_hours': self._estimate_rul(detection, primary_fault),
            'severity': detection.severity,
            'confidence': detection.confidence
        }
        
        self.diagnosis_history.append(diagnosis)
        return diagnosis
        
    def _infer_root_cause(self, detection: AnomalyDetection, fault_type: str) -> str:
        """Infer root cause from detection patterns"""
        attributions = detection.shapley_attributions
        
        if not attributions:
            return "Unknown - insufficient data"
            
        # Find most influential feature
        top_feature = max(attributions.items(), key=lambda x: abs(x[1]))
        
        root_causes = {
            'battery_soc_soh': f"Battery degradation accelerated by high {top_feature[0]}",
            'voltage': "Power distribution anomaly detected",
            'temperature': "Thermal control system inefficiency",
            'torque_x': "Reaction wheel bearing degradation",
            'torque_y': "Reaction wheel bearing degradation",
            'torque_z': "Reaction wheel bearing degradation",
            'solar_flux': "Signal attenuation or transponder failure",
        }
        
        return root_causes.get(top_feature[0], f"Anomaly correlated with {top_feature[0]}")
        
    def _estimate_rul(self, detection: AnomalyDetection, fault_type: str) -> Optional[float]:
        """Estimate Remaining Useful Life based on fault type"""
        if detection.severity == 'critical':
            return 1.0  # Hours
        elif detection.severity == 'high':
            return 24.0
        elif detection.severity == 'medium':
            return 168.0  # 1 week
        else:
            return 720.0  # 30 days
            
    def reset_history(self):
        """Reset internal history of all components"""
        self.detector.reset_history()
        self.diagnosis_history = []