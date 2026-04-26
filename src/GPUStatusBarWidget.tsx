import React, { useEffect, useState } from 'react';
import { VDomRenderer } from '@jupyterlab/apputils';
import { ContentsManager } from '@jupyterlab/services';

/**
 * Interface for GPU metrics.
 */
interface IGPUInfo {
  index: number;
  utilization: number;
  memory_used: number;
  memory_total: number;
}

const contentsManager = new ContentsManager();

/**
 * A React component for the GPU status bar item.
 */
const GPUStatusComponent = ({ storagePath }: { storagePath: string }): JSX.Element => {
  const [gpuData, setGpuData] = useState<IGPUInfo[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [currentRate, setCurrentRate] = useState<number>(5);

  const fetchStatus = async () => {
    try {
      // Use ContentsManager to read the file safely
      const fileModel = await contentsManager.get(`${storagePath}/gpu_status.json`, { content: true });
      const payload = JSON.parse(fileModel.content);
      
      if (payload.error) { throw new Error(payload.error); }
      
      setGpuData(Array.isArray(payload.data) ? payload.data : []);
      
      if (payload.refresh_rate && payload.refresh_rate !== currentRate) {
        setCurrentRate(payload.refresh_rate);
      }
      
      setError(null);
    } catch (err: any) {
      setError(err.message || 'Error');
    }
  };

  useEffect(() => {
    fetchStatus();
    const interval = setInterval(fetchStatus, currentRate * 1000);
    return () => clearInterval(interval);
  }, [storagePath, currentRate]);

  if (error) {
    return <span title={error} style={{ color: '#e74c3c' }}>GPU: !</span>;
  }

  if (gpuData.length === 0) {
    return <span>GPU: ...</span>;
  }

  return (
    <>
      {gpuData.map((gpu, i) => (
        <span
          key={gpu.index}
          title={`GPU ${gpu.index}: ${gpu.utilization}% | ${gpu.memory_used}/${gpu.memory_total} MiB`}
          style={{ marginLeft: i > 0 ? '8px' : '0' }}
        >
          GPU{gpu.index}: {gpu.utilization}% ({Math.round(gpu.memory_used / 1024)}/{Math.round(gpu.memory_total / 1024)}GB)
        </span>
      ))}
    </>
  );
};

/**
 * A VDomRenderer for the GPU status bar item.
 */
export class GPUStatusBarWidget extends VDomRenderer<null> {
  constructor(private _storagePath: string) {
    super(null);
    this.addClass('jp-GPUStatus');
  }

  set storagePath(value: string) {
    this._storagePath = value;
    this.update();
  }

  render(): JSX.Element {
    return <GPUStatusComponent storagePath={this._storagePath} />;
  }
}
