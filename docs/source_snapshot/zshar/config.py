"""Protocol constants: unseen-class folds, sensor groups, windows and training settings (TEZARNet paper setup)."""

# Rotating unseen-class folds (TEZARNet main.py fold_mapping; same as Tong et al. 2021 for DaLiAc / PAMAP2).
FOLDS = {
    "pamap2": [["watching TV", "house cleaning", "standing", "ascending stairs"],
               ["walking", "rope jumping", "sitting", "descending stairs"],
               ["playing soccer", "lying", "vacuum cleaning", "computer work"],
               ["cycling", "running", "Nordic walking"],
               ["ironing", "car driving", "folding laundry"]],
    "daliac": [["sitting", "vacuuming", "descending stairs"], ["lying", "sweeping", "treadmill running"],
               ["standing", "walking", "cycling"], ["washing dishes", "ascending stairs", "rope jumping"]],
    "mhealth": [["Standing still", "Climbing stairs", "Cycling"], ["Sitting and relaxing", "Waist bends forward", "Jogging"],
                ["Lying down", "Frontal elevation of arms", "Running"],
                ["Walking", "Knees bending (crouching)", "Jump front & back"]],
}

# One ResMiniNet branch per body sensor: column positions in each reader's channel order.
GROUPS = {
    "mhealth": {"ankle": range(0, 6), "arm": range(6, 12)},                        # acc + gyro per location
    "daliac": {"s1": range(0, 6), "s2": range(6, 12), "s3": range(12, 18), "s4": range(18, 24)},
    "pamap2": {"hand": range(0, 9), "chest": range(9, 18), "ankle": range(18, 27)},  # acc16 + gyro + mag per IMU
}

WINDOW = 5.21                                              # seconds
OVERLAP = {"mhealth": 4.21, "daliac": 1.0, "pamap2": 0.1}  # matches the window counts of the TEZARNet paper (Table 1)
L = 64                                                     # each channel resampled to 64 points -> 64 x 64 GADF images

LAMBDA, LR, EPOCHS, BS = 1e-3, 1e-3, 50, 64                # loss weight, Adam lr, epochs, batch size (paper)
NORM_TO = 40.0                                             # class vectors rescaled to this mean norm (TSN logits ~40)

# PAMAP2 Optional-activity files are linked as subject110-114; they belong to these participants.
PAMAP2_OPTIONAL = {110: 101, 111: 105, 112: 106, 113: 108, 114: 109}
PEOPLE = {"pamap2": list(range(101, 110)), "mhealth": list(range(1, 11)), "daliac": list(range(1, 20))}

DATA_FILES = {"mhealth": "mhealth/mhealth_raw_data.csv", "daliac": "daliac", "pamap2": "pamap2"}
VIDEO_FOLDERS = {"mhealth": "MHEALTH", "daliac": "DaLiAc", "pamap2": "PAMPA2"}   # folder names in the authors' video set
