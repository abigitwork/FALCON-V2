import os
import sys
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
import pandas as pd
import numpy as np
import glob
from health_model import LSTMHealthForecaster
from data_preprocessor import DataPreprocessor

class TelemetryDataset(Dataset):
    """
    PyTorch Dataset for loading and windowing telemetry files.
    """
    def __init__(self, file_paths, seq_len=30, pred_len=15):
        self.seq_len = seq_len
        self.pred_len = pred_len
        
        # Instantiate a preprocessor to fetch feature names and scaling parameters
        prep = DataPreprocessor()
        self.feature_names = prep.feature_names
        self.scaler_params = prep.scaler_params
        
        self.X_data = []
        self.Y_data = []
        
        for file_path in file_paths:
            df = pd.read_csv(file_path)
            
            # Extract relevant columns and normalize
            data_normalized = np.zeros((len(df), len(self.feature_names)), dtype=np.float32)
            for idx, name in enumerate(self.feature_names):
                raw_values = df[name].values
                mean, std = self.scaler_params[name]
                data_normalized[:, idx] = (raw_values - mean) / std
                
            # Generate sliding windows
            total_window = seq_len + pred_len
            for i in range(len(df) - total_window + 1):
                window = data_normalized[i : i + total_window]
                x_seq = window[:seq_len]
                y_seq = window[seq_len:]
                
                self.X_data.append(x_seq)
                self.Y_data.append(y_seq)
                
        self.X_data = np.array(self.X_data, dtype=np.float32)
        self.Y_data = np.array(self.Y_data, dtype=np.float32)
        print(f"Loaded {len(file_paths)} files. Total sequences generated: {len(self.X_data)}")

    def __len__(self):
        return len(self.X_data)

    def __getitem__(self, idx):
        return torch.tensor(self.X_data[idx]), torch.tensor(self.Y_data[idx])

def train():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device for training: {device}")
    
    # 1. Fetch file lists
    train_files = glob.glob("data/train_*.csv")
    val_files = glob.glob("data/val_*.csv")
    
    if not train_files:
        raise ValueError("No training files found in 'data/' directory. Run 'generate_dataset.py' first.")
        
    print("Training files:", [os.path.basename(f) for f in train_files])
    print("Validation files:", [os.path.basename(f) for f in val_files])
    
    # 2. Create datasets and loaders
    train_dataset = TelemetryDataset(train_files, seq_len=30, pred_len=15)
    val_dataset = TelemetryDataset(val_files, seq_len=30, pred_len=15)
    
    train_loader = DataLoader(train_dataset, batch_size=128, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=128, shuffle=False)
    
    # 3. Instantiate model
    model = LSTMHealthForecaster(input_dim=19, hidden_size=64, num_layers=2, pred_len=15).to(device)
    
    criterion = nn.MSELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
    
    # 4. Training Loop
    epochs = 12
    best_val_loss = float('inf')
    
    print("\nStarting LSTM Training...")
    for epoch in range(epochs):
        model.train()
        train_loss = 0.0
        for X, Y in train_loader:
            X, Y = X.to(device), Y.to(device)
            
            optimizer.zero_grad()
            pred = model(X)
            loss = criterion(pred, Y)
            loss.backward()
            optimizer.step()
            
            train_loss += loss.item() * X.size(0)
            
        train_loss /= len(train_loader.dataset)
        
        # Validation
        model.eval()
        val_loss = 0.0
        with torch.no_grad():
            for X, Y in val_loader:
                X, Y = X.to(device), Y.to(device)
                pred = model(X)
                loss = criterion(pred, Y)
                val_loss += loss.item() * X.size(0)
        val_loss /= len(val_loader.dataset)
        
        print(f"Epoch {epoch+1:02d}/{epochs:02d} | Train MSE: {train_loss:.5f} | Val MSE: {val_loss:.5f}")
        
        # Save best model
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            torch.save(model.state_dict(), "lstm_health_model.pth")
            
    print(f"\nTraining completed! Best Validation Loss: {best_val_loss:.5f}")
    print("Trained model weights saved as 'lstm_health_model.pth'.")

def log_change(filename, change_title, what_changed, why, status="DONE"):
    import datetime, os
    entry = f"""
## [{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] — {change_title}
**File:** {filename}
**What changed:** {what_changed}
**Why:** {why}
**Status:** {status}
"""
    log_path = os.path.join(os.path.dirname(__file__), "FALCON_devlog.md")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(entry)
    print(f"[DEVLOG] {change_title} logged.")

if __name__ == "__main__":
    train()
    log_change(
        filename="train_model.py",
        change_title="Model training script executed",
        what_changed="Trained LSTM neural network weights using simulated flight datasets",
        why="Optimize prediction loss on forecast telemetry windows"
    )

    # Auto-update FALCON project report
    try:
        from report_updater import update_report_timestamp
        update_report_timestamp()
    except ImportError:
        import sys
        import os
        current = os.path.abspath(__file__)
        while current and current != os.path.dirname(current):
            current = os.path.dirname(current)
            if os.path.exists(os.path.join(current, "report_updater.py")):
                sys.path.append(current)
                try:
                    from report_updater import update_report_timestamp
                    update_report_timestamp()
                except ImportError:
                    pass
                break
