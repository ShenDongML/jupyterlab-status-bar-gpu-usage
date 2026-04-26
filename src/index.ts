import {
  JupyterFrontEnd,
  JupyterFrontEndPlugin
} from '@jupyterlab/application';

import { IStatusBar } from '@jupyterlab/statusbar';
import { ISettingRegistry } from '@jupyterlab/settingregistry';
import { ICommandPalette } from '@jupyterlab/apputils';
import { ContentsManager } from '@jupyterlab/services';
import { GPUStatusBarWidget } from './GPUStatusBarWidget';

const DEFAULT_PATH = 'jupyter_gpu_stats';

const plugin: JupyterFrontEndPlugin<void> = {
  id: 'jupyterlab-gpu-status:plugin',
  description: 'JupyterLab extension to monitor GPU usage in status bar',
  autoStart: true,
  requires: [IStatusBar, ISettingRegistry, ICommandPalette],
  activate: (app: JupyterFrontEnd, statusBar: IStatusBar, settingRegistry: ISettingRegistry, palette: ICommandPalette) => {
    console.log('JupyterLab extension jupyterlab-gpu-status is activated!');
    
    let currentStoragePath = DEFAULT_PATH;
    let targetStoragePath = DEFAULT_PATH;
    let currentRate = 5;
    const widget = new GPUStatusBarWidget(currentStoragePath);
    let autoRestartEnabled = true;
    const contentsManager = new ContentsManager();

    // Helper to write config file to workspace root
    const writeConfig = async (rate: number, path: string) => {
      try {
        const payload = {
          refresh_rate: rate,
          storage_path: path,
          last_update: Date.now()
        };
        
        await contentsManager.save('jupyterlab_gpu_config.json', {
          type: 'file',
          format: 'text',
          content: JSON.stringify(payload)
        });
        console.log('GPU Config synced to root successfully.');
      } catch (e) {
        console.error('Failed to sync GPU config:', e);
      }
    };

    app.commands.addCommand('jupyterlab-gpu-status:restart-daemon', {
      label: 'Restart GPU Daemon',
      execute: () => writeConfig(currentRate, targetStoragePath)
    });
    palette.addItem({ command: 'jupyterlab-gpu-status:restart-daemon', category: 'GPU' });

    // Monitoring Loop
    setInterval(async () => {
      try {
        const fileModel = await contentsManager.get(`${currentStoragePath}/gpu_status.json`, { content: true });
        const payload = JSON.parse(fileModel.content);
        
        if (payload.storage_path && payload.storage_path !== currentStoragePath) {
          currentStoragePath = payload.storage_path;
          widget.storagePath = payload.storage_path;
        }

        const now = Date.now() / 1000;
        if (autoRestartEnabled && payload.timestamp && (now - payload.timestamp > 30)) {
           writeConfig(currentRate, targetStoragePath);
        }
      } catch (e: any) {
        // If current path fails, but we have a new target, check if target is ready
        if (targetStoragePath !== currentStoragePath) {
          try {
             await contentsManager.get(`${targetStoragePath}/gpu_status.json`, { content: false });
             currentStoragePath = targetStoragePath;
             widget.storagePath = targetStoragePath;
          } catch (e2) {
             // Not ready yet, daemon might still be moving
          }
        } else if (autoRestartEnabled) {
           // Daemon is likely down
           writeConfig(currentRate, targetStoragePath);
        }
      }
    }, 10000);

    // Watch settings
    settingRegistry.load(plugin.id).then(settings => {
      const onSettingsChanged = (changedSettings: ISettingRegistry.ISettings) => {
        const newPath = (changedSettings.get('storagePath').composite as string) || DEFAULT_PATH;
        const newRate = (changedSettings.get('refreshRate').composite as number) || 5;
        autoRestartEnabled = (changedSettings.get('autoRestart').composite as boolean);
        const trigger = (changedSettings.get('triggerRestart').composite as boolean);

        let mustSync = false;
        
        if (newPath !== targetStoragePath || newRate !== currentRate) {
           targetStoragePath = newPath;
           currentRate = newRate;
           mustSync = true;
        }

        if (trigger) {
           mustSync = true;
           // Reset toggle
           changedSettings.set('triggerRestart', false);
        }

        if (mustSync) {
           writeConfig(currentRate, targetStoragePath);
        }
      };
      
      settings.changed.connect(onSettingsChanged);
      onSettingsChanged(settings);
    }).catch(reason => {
      console.error('Failed to load settings', reason);
    });

    statusBar.registerStatusItem('jupyterlab-gpu-status:item', {
      item: widget, align: 'right', rank: 0, priority: 0
    });
  }
};

export default plugin;
