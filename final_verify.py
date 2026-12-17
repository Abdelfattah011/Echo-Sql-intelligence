# FINAL VERIFICATION
import streamlit as st

# Test that st is defined after import
print("Testing st import...")
print(f"st is defined: {'st' in globals()}")

# Test page config
try:
    st.set_page_config(page_title="Test", layout="wide")
    print("✓ st.set_page_config works")
except Exception as e:
    print(f"✗ st.set_page_config failed: {e}")

# Test st.markdown
try:
    st.markdown("Hello World")
    print("✓ st.markdown works")
except Exception as e:
    print(f"✗ st.markdown failed: {e}")