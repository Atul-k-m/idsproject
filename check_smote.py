try:
    from imblearn.over_sampling import SMOTE
    print("SMOTE import successful")
except Exception as e:
    print(f"Import failed: {e}")
    import sklearn
    print(f"Sklearn version: {sklearn.__version__}")
