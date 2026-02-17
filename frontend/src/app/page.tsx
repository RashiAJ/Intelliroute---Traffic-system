"use client";
import { useEffect, useMemo, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  fetchVehicleCount,
  fetchSignalStatus,
  fetchAlerts,
  fetchTrafficData,
  overrideSignal,
  toggleManualOverride,
  fetchCameraStatus,
  controlCameras,
  testCamera,
  getVideoFeedUrl,
  getVideoFrame,
  initializeRLAgent,
  getRLSignalDecision,
  simulateRLTraffic,
  getRLStatus,
  getRLTrainingData,
  type SignalColor,
  type TrafficHistoryPoint,
  type VehicleCounts,
  type SignalStatus,
  type AlertData,
  type CameraStatus,
  type RLStatus,
  type RLSimulationResult,
  type RLTrainingData,
} from "@/lib/api";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";

function SignalLight({ color }: { color: SignalColor }) {
  const isActive = (c: SignalColor) => (c === color ? "opacity-100" : "opacity-30");
  return (
    <div className="flex items-center gap-2">
      <span className={`h-4 w-4 rounded-full bg-red-600 ${isActive("red")}`} />
      <span className={`h-4 w-4 rounded-full bg-yellow-400 ${isActive("yellow")}`} />
      <span className={`h-4 w-4 rounded-full bg-green-600 ${isActive("green")}`} />
    </div>
  );
}

export default function Home() {
  const [vehicleCounts, setVehicleCounts] = useState<VehicleCounts>({ north: 0, south: 0, east: 0, west: 0 });
  const [signals, setSignals] = useState<SignalStatus>({
    signals: {
      north: { color: "red", seconds_remaining: 0 },
      south: { color: "red", seconds_remaining: 0 },
      east: { color: "red", seconds_remaining: 0 },
      west: { color: "red", seconds_remaining: 0 }
    },
    manual_override: false
  });
  const [alerts, setAlerts] = useState<AlertData>({ 
    ambulance_detected: false, 
    green_corridor: false, 
    ambulance_count: 0, 
    ambulance_from: null, 
    ambulance_to: null 
  });
  const [history, setHistory] = useState<TrafficHistoryPoint[]>([]);
  const [cameraStatus, setCameraStatus] = useState<CameraStatus>({
    live_cameras: false,
    cameras_running: false,
    camera_configs: {}
  });
  const [videoError, setVideoError] = useState<string | null>(null);
  
  // RL System State
  const [rlStatus, setRLStatus] = useState<RLStatus>({
    rl_enabled: false,
    agent_initialized: false,
    environment_initialized: false,
    training_stats: { episodes: 0, training_time: 0, final_avg_reward: 0, final_avg_waiting_time: 0 }
  });
  const [rlSimulation, setRLSimulation] = useState<RLSimulationResult | null>(null);
  const [rlTrainingData, setRLTrainingData] = useState<RLTrainingData | null>(null);
  const [rlLoading, setRLLoading] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [vc, sig, al, hist, cam, rlStat] = await Promise.all([
          fetchVehicleCount(),
          fetchSignalStatus(),
          fetchAlerts(),
          fetchTrafficData(),
          fetchCameraStatus(),
          getRLStatus(),
        ]);
        if (!cancelled) {
          setVehicleCounts(vc);
          setSignals(sig);
          setAlerts(al);
          setHistory(hist);
          setCameraStatus(cam);
          setRLStatus(rlStat);
        }
      } catch (err) {
        if (!cancelled) {
          // Keep UI responsive; do not crash on transient errors
        }
      }
    }
    load();
    const id = setInterval(load, 3000);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, []);

  const congestion = useMemo(() => {
    if (history.length === 0) return "low" as const;
    return history[history.length - 1].congestion;
  }, [history]);

  const handleOverride = async (direction: keyof VehicleCounts, c: SignalColor) => {
    await overrideSignal(direction, c);
    const latest = await fetchSignalStatus();
    setSignals(latest);
  };

  const handleManualOverride = async () => {
    const newOverrideState = !signals.manual_override;
    await toggleManualOverride(newOverrideState);
    const latest = await fetchSignalStatus();
    setSignals(latest);
  };

  const handleCameraToggle = async () => {
    try {
      const result = await controlCameras("toggle");
      if (result.ok) {
        const latest = await fetchCameraStatus();
        setCameraStatus(latest);
      }
    } catch (error) {
      console.error("Failed to toggle cameras:", error);
    }
  };

  const handleTestCamera = async (direction: string) => {
    try {
      const result = await testCamera(direction);
      alert(`${direction} camera: ${result.message}`);
    } catch (error) {
      alert(`Failed to test ${direction} camera`);
    }
  };

  // RL System Handlers
  const handleInitializeRL = async () => {
    setRLLoading(true);
    try {
      const result = await initializeRLAgent(50);
      if (result.ok) {
        const latestStatus = await getRLStatus();
        setRLStatus(latestStatus);
        alert(`RL Agent trained successfully! Training time: ${result.training_stats.training_time.toFixed(2)}s`);
      }
    } catch (error) {
      alert("Failed to initialize RL agent");
    } finally {
      setRLLoading(false);
    }
  };

  const handleRLSimulation = async () => {
    try {
      const simulation = await simulateRLTraffic();
      setRLSimulation(simulation);
    } catch (error) {
      console.error("Failed to get RL simulation:", error);
    }
  };

  const handleRLSignalDecision = async () => {
    try {
      const decision = await getRLSignalDecision();
      if (decision.ok) {
        alert(`RL Recommendation: ${decision.action_name}\nReasoning: ${decision.reasoning}\nConfidence: ${decision.confidence.toFixed(2)}`);
      }
    } catch (error) {
      alert("Failed to get RL signal decision");
    }
  };

  const handleLoadRLTrainingData = async () => {
    try {
      const trainingData = await getRLTrainingData();
      setRLTrainingData(trainingData);
    } catch (error) {
      console.error("Failed to load RL training data:", error);
    }
  };

  return (
    <div className="min-h-screen bg-white p-6 md:p-8">
      <div className="mx-auto max-w-7xl grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
        <Card className="lg:col-span-2">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-black">Live Feed & Vehicle Count (4-Way Junction)</CardTitle>
            <div className="flex items-center gap-2">
              <Badge className={cameraStatus.live_cameras ? "bg-green-100 text-green-800 border-green-600" : "bg-yellow-100 text-yellow-800 border-yellow-600"}>
                {cameraStatus.live_cameras ? "LIVE" : "SIMULATION"}
              </Badge>
              <Button 
                onClick={handleCameraToggle}
                variant={cameraStatus.live_cameras ? "destructive" : "default"}
                size="sm"
              >
                {cameraStatus.live_cameras ? "Stop Cameras" : "Start Cameras"}
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            <div className="w-full h-[600px] bg-neutral-300 rounded-lg relative overflow-hidden">
              {/* Full-size Traffic Junction Image */}
              <img 
                src="/istockphoto-520780468-170667a.jpg" 
                alt="Traffic Junction" 
                className="w-full h-full object-cover"
              />
              
              {/* North Direction Overlay - Top */}
              <div className="absolute top-6 left-1/2 transform -translate-x-1/2 bg-black bg-opacity-80 text-white px-4 py-3 rounded-lg shadow-lg">
                <div className="text-center">
                  <div className="text-lg font-bold">NORTH</div>
                  <div className="text-3xl font-extrabold text-green-400">{vehicleCounts.north}</div>
                  <div className="text-sm mb-2">vehicles</div>
                  <div className="flex items-center justify-center gap-2 mb-1">
                    <div className={`w-4 h-4 rounded-full ${signals.signals.north.color === 'red' ? 'bg-red-500' : signals.signals.north.color === 'yellow' ? 'bg-yellow-400' : 'bg-green-500'}`}></div>
                    <div className="text-sm font-semibold capitalize">{signals.signals.north.color}</div>
                  </div>
                  <div className="text-lg font-bold">
                    {signals.signals.north.seconds_remaining === 999 ? '∞' : `${signals.signals.north.seconds_remaining}s`}
                  </div>
                  <div className="mt-1">
                    <Badge 
                      className={`text-xs ${cameraStatus.camera_configs.north?.enabled ? "border-green-500 text-green-700 bg-green-50" : "border-red-500 text-red-700 bg-red-50"}`}
                    >
                      {cameraStatus.camera_configs.north?.enabled ? "CAM ON" : "CAM OFF"}
                    </Badge>
                  </div>
                </div>
              </div>

              {/* South Direction Overlay - Bottom */}
              <div className="absolute bottom-6 left-1/2 transform -translate-x-1/2 bg-black bg-opacity-80 text-white px-4 py-3 rounded-lg shadow-lg">
                <div className="text-center">
                  <div className="text-lg font-bold">SOUTH</div>
                  <div className="text-3xl font-extrabold text-green-400">{vehicleCounts.south}</div>
                  <div className="text-sm mb-2">vehicles</div>
                  <div className="flex items-center justify-center gap-2 mb-1">
                    <div className={`w-4 h-4 rounded-full ${signals.signals.south.color === 'red' ? 'bg-red-500' : signals.signals.south.color === 'yellow' ? 'bg-yellow-400' : 'bg-green-500'}`}></div>
                    <div className="text-sm font-semibold capitalize">{signals.signals.south.color}</div>
                  </div>
                  <div className="text-lg font-bold">
                    {signals.signals.south.seconds_remaining === 999 ? '∞' : `${signals.signals.south.seconds_remaining}s`}
                  </div>
                  <div className="mt-1">
                    <Badge 
                      className={`text-xs ${cameraStatus.camera_configs.south?.enabled ? "border-green-500 text-green-700 bg-green-50" : "border-red-500 text-red-700 bg-red-50"}`}
                    >
                      {cameraStatus.camera_configs.south?.enabled ? "CAM ON" : "CAM OFF"}
                    </Badge>
                  </div>
                </div>
              </div>

              {/* East Direction Overlay - Right */}
              <div className="absolute top-1/2 right-6 transform -translate-y-1/2 bg-black bg-opacity-80 text-white px-4 py-3 rounded-lg shadow-lg">
                <div className="text-center">
                  <div className="text-lg font-bold">EAST</div>
                  <div className="text-3xl font-extrabold text-green-400">{vehicleCounts.east}</div>
                  <div className="text-sm mb-2">vehicles</div>
                  <div className="flex items-center justify-center gap-2 mb-1">
                    <div className={`w-4 h-4 rounded-full ${signals.signals.east.color === 'red' ? 'bg-red-500' : signals.signals.east.color === 'yellow' ? 'bg-yellow-400' : 'bg-green-500'}`}></div>
                    <div className="text-sm font-semibold capitalize">{signals.signals.east.color}</div>
                  </div>
                  <div className="text-lg font-bold">
                    {signals.signals.east.seconds_remaining === 999 ? '∞' : `${signals.signals.east.seconds_remaining}s`}
                  </div>
                  <div className="mt-1">
                    <Badge 
                      className={`text-xs ${cameraStatus.camera_configs.east?.enabled ? "border-green-500 text-green-700 bg-green-50" : "border-red-500 text-red-700 bg-red-50"}`}
                    >
                      {cameraStatus.camera_configs.east?.enabled ? "CAM ON" : "CAM OFF"}
                    </Badge>
                  </div>
                </div>
              </div>

              {/* West Direction Overlay - Left */}
              <div className="absolute top-1/2 left-6 transform -translate-y-1/2 bg-black bg-opacity-80 text-white px-4 py-3 rounded-lg shadow-lg">
                <div className="text-center">
                  <div className="text-lg font-bold">WEST</div>
                  <div className="text-3xl font-extrabold text-green-400">{vehicleCounts.west}</div>
                  <div className="text-sm mb-2">vehicles</div>
                  <div className="flex items-center justify-center gap-2 mb-1">
                    <div className={`w-4 h-4 rounded-full ${signals.signals.west.color === 'red' ? 'bg-red-500' : signals.signals.west.color === 'yellow' ? 'bg-yellow-400' : 'bg-green-500'}`}></div>
                    <div className="text-sm font-semibold capitalize">{signals.signals.west.color}</div>
                  </div>
                  <div className="text-lg font-bold">
                    {signals.signals.west.seconds_remaining === 999 ? '∞' : `${signals.signals.west.seconds_remaining}s`}
                  </div>
                  <div className="mt-1">
                    <Badge 
                      className={`text-xs ${cameraStatus.camera_configs.west?.enabled ? "border-green-500 text-green-700 bg-green-50" : "border-red-500 text-red-700 bg-red-50"}`}
                    >
                      {cameraStatus.camera_configs.west?.enabled ? "CAM ON" : "CAM OFF"}
                    </Badge>
                  </div>
                </div>
              </div>

              {/* Status Indicators - Top Left */}
              <div className="absolute top-4 left-4 flex flex-col gap-2">
                <div className={`px-3 py-1 rounded-full text-sm font-semibold ${cameraStatus.live_cameras ? 'bg-green-600 text-white' : 'bg-yellow-600 text-white'}`}>
                  {cameraStatus.live_cameras ? 'LIVE' : 'SIMULATION'}
                </div>
                <div className={`px-3 py-1 rounded-full text-sm font-semibold ${rlStatus.rl_enabled ? 'bg-blue-600 text-white' : 'bg-gray-600 text-white'}`}>
                  {rlStatus.rl_enabled ? 'RL ACTIVE' : 'RL INACTIVE'}
                </div>
                {signals.manual_override && (
                  <div className="px-3 py-1 rounded-full text-sm font-semibold bg-yellow-600 text-white">
                    MANUAL OVERRIDE
                  </div>
                )}
              </div>

              {/* Emergency Alert Overlay - Center */}
              {alerts.green_corridor && (
                <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 bg-red-600 text-white px-6 py-4 rounded-lg border-2 border-yellow-400 shadow-lg">
                  <div className="text-center">
                    <div className="text-2xl font-bold">EMERGENCY</div>
                    <div className="text-lg">GREEN CORRIDOR ACTIVE</div>
                    <div className="text-sm mt-2">
                      {alerts.ambulance_from?.toUpperCase()} → {alerts.ambulance_to?.toUpperCase()}
                    </div>
                  </div>
                </div>
              )}

            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-black">Traffic Signals (4-Way)</CardTitle>
            <Button 
              onClick={handleManualOverride}
              variant={signals.manual_override ? "destructive" : "outline"}
              className="text-sm"
            >
              {signals.manual_override ? "Exit Manual" : "Manual Override"}
            </Button>
          </CardHeader>
          <CardContent>
            {signals.manual_override && (
              <div className="mb-4 p-3 bg-yellow-100 border-2 border-yellow-500 rounded-lg">
                <div className="text-center font-bold text-yellow-800">
                  MANUAL OVERRIDE MODE - ALL SIGNALS YELLOW
                </div>
              </div>
            )}
            
            {/* Controls Box */}
            <div className="mb-6 bg-white border-2 border-neutral-200 rounded-lg p-4 shadow-sm">
              <div className="text-center mb-3">
                <h4 className="text-lg font-semibold text-neutral-800">Controls</h4>
              </div>
              <div className="space-y-3">
                <Button 
                  onClick={handleCameraToggle}
                  variant={cameraStatus.live_cameras ? "destructive" : "default"}
                  size="sm"
                  className="w-full"
                >
                  {cameraStatus.live_cameras ? "Stop Cameras" : "Start Cameras"}
                </Button>
                
                {/* RL Controls */}
                <div className="border-t pt-3">
                  <div className="text-sm font-semibold text-neutral-700 mb-2">RL System</div>
                  <div className="space-y-2">
                    <Button 
                      onClick={handleInitializeRL}
                      disabled={rlLoading || rlStatus.rl_enabled}
                      size="sm"
                      className="w-full"
                      variant={rlStatus.rl_enabled ? "outline" : "default"}
                    >
                      {rlLoading ? "Training..." : rlStatus.rl_enabled ? "RL Active" : "Train RL"}
                    </Button>
                    {rlStatus.rl_enabled && (
                      <div className="grid grid-cols-2 gap-2">
                        <Button 
                          onClick={handleRLSimulation}
                          size="sm"
                          variant="outline"
                          className="text-xs"
                        >
                          Simulate
                        </Button>
                        <Button 
                          onClick={handleRLSignalDecision}
                          size="sm"
                          variant="outline"
                          className="text-xs"
                        >
                          Get Decision
                        </Button>
                      </div>
                    )}
                  </div>
                </div>
                
                {/* Camera Test Buttons */}
                <div className="border-t pt-3">
                  <div className="text-sm font-semibold text-neutral-700 mb-2">Test Cameras</div>
                  <div className="grid grid-cols-2 gap-2">
                    {(["north", "south", "east", "west"] as const).map((direction) => (
                      <Button 
                        key={direction}
                        size="sm" 
                        variant="outline"
                        onClick={() => handleTestCamera(direction)}
                        className="text-xs"
                      >
                        {direction}
                      </Button>
                    ))}
                  </div>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              {(["north", "south", "east", "west"] as const).map((direction) => (
                <div key={direction} className="border-2 border-neutral-300 rounded-lg p-3">
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-semibold capitalize">{direction}</span>
                    <SignalLight color={signals.signals[direction].color} />
                  </div>
                  <div className="text-2xl font-extrabold text-neutral-900 mb-2">
                    {signals.signals[direction].seconds_remaining === 999 ? "∞" : `${signals.signals[direction].seconds_remaining}s`}
                  </div>
                  <div className="flex gap-1">
                    <Button 
                      size="sm" 
                      onClick={() => handleOverride(direction, "red")}
                      disabled={signals.manual_override}
                    >
                      R
                    </Button>
                    <Button 
                      size="sm" 
                      variant="outline" 
                      onClick={() => handleOverride(direction, "yellow")}
                      disabled={signals.manual_override}
                    >
                      Y
                    </Button>
                    <Button 
                      size="sm" 
                      className="bg-green-600 hover:bg-green-700 text-white"
                      onClick={() => handleOverride(direction, "green")}
                      disabled={signals.manual_override}
                    >
                      G
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-3">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-black">Alerts & EMS Priority</CardTitle>
            {alerts.ambulance_detected ? (
              <Badge className="border-red-600 text-red-800 bg-red-100">
                {alerts.ambulance_count} Ambulance{alerts.ambulance_count > 1 ? 's' : ''} Detected
              </Badge>
            ) : (
              <Badge className="border-green-700 text-green-900 bg-green-100">Normal</Badge>
            )}
          </CardHeader>
          <CardContent>
            <div className={`p-4 rounded-md ${alerts.green_corridor ? "bg-green-100 border-2 border-green-500" : "bg-neutral-100"}`}>
              {alerts.green_corridor && alerts.ambulance_from && alerts.ambulance_to ? (
                <div className="space-y-2">
                  <div className="font-bold text-green-800">GREEN CORRIDOR ACTIVE</div>
                  <div className="text-sm text-green-700">
                    <strong>Route:</strong> {alerts.ambulance_from.toUpperCase()} → {alerts.ambulance_to.toUpperCase()}
                  </div>
                  <div className="text-sm text-green-700">
                    <strong>Ambulances:</strong> {alerts.ambulance_count}
                  </div>
                  <div className="text-xs text-green-600">
                    Signals GREEN for ambulance path, RED for other directions
                  </div>
                </div>
              ) : (
                <div className="text-neutral-600">No Priority Override</div>
              )}
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-black">Traffic Flow (Total vehicles/min)</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={history.map(h => ({ ...h, time: new Date(h.timestamp * 1000).toLocaleTimeString() }))}>
                  <XAxis dataKey="time" hide={false} minTickGap={24} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Line type="monotone" dataKey="vehicles_per_min" stroke="#111827" strokeWidth={3} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-black">Congestion</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-3 gap-2">
              {(["low", "medium", "high"] as const).map(level => (
                <div key={level} className={`rounded-md p-6 text-center capitalize font-bold text-neutral-900 ${
                  level === "low" ? "bg-green-200" : level === "medium" ? "bg-yellow-200" : "bg-red-200"
                } ${level === congestion ? "ring-4 ring-black" : "opacity-80"}`}>
                  {level}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* RL System Card */}
        <Card className="lg:col-span-3">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-black">AI Traffic Optimization (RL)</CardTitle>
            <div className="flex items-center gap-2">
              <Badge className={rlStatus.rl_enabled ? "bg-blue-100 text-blue-800 border-blue-600" : "bg-gray-100 text-gray-800 border-gray-600"}>
                {rlStatus.rl_enabled ? "ACTIVE" : "INACTIVE"}
              </Badge>
              <Button 
                onClick={handleInitializeRL}
                disabled={rlLoading || rlStatus.rl_enabled}
                variant={rlStatus.rl_enabled ? "outline" : "default"}
                size="sm"
              >
                {rlLoading ? "Training..." : rlStatus.rl_enabled ? "RL Active" : "Initialize RL"}
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              
              {/* RL Status */}
              <div className="space-y-3">
                <h4 className="font-semibold text-neutral-800">System Status</h4>
                <div className="space-y-2">
                  <div className="flex justify-between">
                    <span className="text-sm text-neutral-600">Agent:</span>
                    <Badge className={rlStatus.agent_initialized ? "bg-green-100 text-green-800" : "bg-red-100 text-red-800"}>
                      {rlStatus.agent_initialized ? "Ready" : "Not Ready"}
                    </Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-sm text-neutral-600">Environment:</span>
                    <Badge className={rlStatus.environment_initialized ? "bg-green-100 text-green-800" : "bg-red-100 text-red-800"}>
                      {rlStatus.environment_initialized ? "Ready" : "Not Ready"}
                    </Badge>
                  </div>
                  {rlStatus.agent_info && (
                    <div className="flex justify-between">
                      <span className="text-sm text-neutral-600">Episodes:</span>
                      <span className="text-sm font-semibold">{rlStatus.agent_info.episodes_trained}</span>
                    </div>
                  )}
                </div>
              </div>

              {/* RL Simulation */}
              <div className="space-y-3">
                <h4 className="font-semibold text-neutral-800">Live Simulation</h4>
                {rlSimulation ? (
                  <div className="space-y-2">
                    <div className="p-3 bg-blue-50 rounded-lg">
                      <div className="text-sm font-semibold text-blue-800">
                        Action: {rlSimulation.action_name}
                      </div>
                      <div className="text-xs text-blue-600 mt-1">
                        Confidence: {(rlSimulation.confidence * 100).toFixed(1)}%
                      </div>
                    </div>
                    <div className="text-xs text-neutral-600">
                      <div>NS Vehicles: {rlSimulation.simulated_state.vehicle_count_lane1}</div>
                      <div>EW Vehicles: {rlSimulation.simulated_state.vehicle_count_lane2}</div>
                      <div>Ambulance: {rlSimulation.simulated_state.ambulance_flag ? "Yes" : "No"}</div>
                    </div>
                    <Button 
                      onClick={handleRLSimulation}
                      size="sm"
                      variant="outline"
                      className="w-full text-xs"
                    >
                      New Simulation
                    </Button>
                  </div>
                ) : (
                  <div className="text-center py-4">
                    <div className="text-sm text-neutral-500 mb-2">No simulation data</div>
                    <Button 
                      onClick={handleRLSimulation}
                      disabled={!rlStatus.rl_enabled}
                      size="sm"
                      variant="outline"
                      className="text-xs"
                    >
                      Run Simulation
                    </Button>
                  </div>
                )}
              </div>

              {/* RL Training Stats */}
              <div className="space-y-3">
                <h4 className="font-semibold text-neutral-800">Training Performance</h4>
                {rlStatus.training_stats.episodes > 0 ? (
                  <div className="space-y-2">
                    <div className="flex justify-between">
                      <span className="text-sm text-neutral-600">Episodes:</span>
                      <span className="text-sm font-semibold">{rlStatus.training_stats.episodes}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-sm text-neutral-600">Training Time:</span>
                      <span className="text-sm font-semibold">{rlStatus.training_stats.training_time.toFixed(1)}s</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-sm text-neutral-600">Avg Reward:</span>
                      <span className="text-sm font-semibold">{rlStatus.training_stats.final_avg_reward.toFixed(2)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-sm text-neutral-600">Avg Wait Time:</span>
                      <span className="text-sm font-semibold">{rlStatus.training_stats.final_avg_waiting_time.toFixed(1)}s</span>
                    </div>
                    <Button 
                      onClick={handleLoadRLTrainingData}
                      size="sm"
                      variant="outline"
                      className="w-full text-xs"
                    >
                      View Learning Curve
                    </Button>
                  </div>
                ) : (
                  <div className="text-center py-4">
                    <div className="text-sm text-neutral-500">No training data</div>
                    <div className="text-xs text-neutral-400 mt-1">Initialize RL to see stats</div>
                  </div>
                )}
              </div>
            </div>

            {/* RL Actions */}
            {rlStatus.rl_enabled && (
              <div className="mt-6 pt-4 border-t">
                <h4 className="font-semibold text-neutral-800 mb-3">RL Actions</h4>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  <Button 
                    onClick={handleRLSimulation}
                    variant="outline"
                    className="flex flex-col items-center p-4 h-auto"
                  >
                    <div className="text-lg mb-1">•</div>
                    <div className="text-sm font-semibold">Simulate Traffic</div>
                    <div className="text-xs text-neutral-500">Generate random scenario</div>
                  </Button>
                  <Button 
                    onClick={handleRLSignalDecision}
                    variant="outline"
                    className="flex flex-col items-center p-4 h-auto"
                  >
                    <div className="text-lg mb-1">•</div>
                    <div className="text-sm font-semibold">Get Decision</div>
                    <div className="text-xs text-neutral-500">AI recommendation</div>
                  </Button>
                  <Button 
                    onClick={handleLoadRLTrainingData}
                    variant="outline"
                    className="flex flex-col items-center p-4 h-auto"
                  >
                    <div className="text-lg mb-1">•</div>
                    <div className="text-sm font-semibold">View Training</div>
                    <div className="text-xs text-neutral-500">Learning curves</div>
                  </Button>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* RL Training Chart */}
        {rlTrainingData && (
          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle className="text-black">RL Learning Curve</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="h-80">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={rlTrainingData.episodes.map((episode, index) => ({
                    episode,
                    reward: rlTrainingData.rewards[index],
                    waiting_time: rlTrainingData.waiting_times[index]
                  }))}>
                    <XAxis dataKey="episode" />
                    <YAxis yAxisId="left" />
                    <YAxis yAxisId="right" orientation="right" />
                    <Tooltip />
                    <Line yAxisId="left" type="monotone" dataKey="reward" stroke="#3b82f6" strokeWidth={2} dot={false} name="Reward" />
                    <Line yAxisId="right" type="monotone" dataKey="waiting_time" stroke="#ef4444" strokeWidth={2} dot={false} name="Waiting Time" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}

