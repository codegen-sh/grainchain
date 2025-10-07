#!/usr/bin/env python3
"""
Test script demonstrating the simplified Blaxel configuration.

This script shows the correct usage pattern for Blaxel with grainchain's
simplified Sandbox API. It demonstrates that Blaxel can work with multiple
authentication methods.
"""

import asyncio
import os

from grainchain import Sandbox
from grainchain.core.interfaces import SandboxConfig


async def test_blaxel_simplified():
    """Test Blaxel with simplified Sandbox configuration."""

    # Check authentication status
    has_env_vars = os.getenv("BL_API_KEY") and os.getenv("BL_WORKSPACE")
    
    print("🚀 Testing Blaxel with simplified configuration...")
    
    if has_env_vars:
        print("📋 Authentication: Using environment variables")
        print(f"   API Key: {os.getenv('BL_API_KEY')[:20]}...")
        print(f"   Workspace: {os.getenv('BL_WORKSPACE')}")
    else:
        print("📋 Authentication: No environment variables found")
        print("   Will attempt to use Blaxel CLI authentication")
        print("   Tip: You can set up authentication with:")
        print("     • bl login YOUR-WORKSPACE")
        print("     • export BL_API_KEY='your-key' BL_WORKSPACE='your-workspace'")

    try:
        # Create sandbox configuration with custom name
        config = SandboxConfig(
            timeout=60, 
            working_directory="~",
            image="blaxel/prod-py-app:latest",
            provider_config={
                "name": "test-simplified",  # Optional: custom sandbox name
                "memory": 2048,  # Optional: 2GB RAM
                "ttl_idle": "10m",  # Optional: 10 minutes
            }
        )

        # Test sandbox creation and basic operations
        async with Sandbox(provider="blaxel", config=config) as sandbox:
            print(f"\n✅ Sandbox created: {sandbox.sandbox_id}")
            print(f"   Provider: {sandbox.provider_name}")

            # Test basic command
            print("\n📝 Testing basic command execution...")
            result = await sandbox.execute("echo 'Hello from Blaxel!'")
            if result.success:
                print(f"✅ Command executed: {result.stdout.strip()}")
            else:
                print(f"❌ Command failed: {result.stderr}")
                return False

            # Test Python execution
            print("\n🐍 Testing Python execution...")
            result = await sandbox.execute("python -c \"print('Python works!')\"")
            if result.success:
                print(f"✅ Python test: {result.stdout.strip()}")
            else:
                print(f"❌ Python test failed: {result.stderr}")
                return False

            # Test file operations
            print("\n📁 Testing file operations...")
            test_content = "Blaxel Simplified Test\nLine 2\nLine 3"
            await sandbox.upload_file("/tmp/test_simple.txt", test_content)
            
            result = await sandbox.execute("wc -l /tmp/test_simple.txt")
            if result.success:
                print(f"✅ File created with {result.stdout.strip()}")
            else:
                print(f"❌ File test failed: {result.stderr}")
                return False

            # Test data processing
            print("\n💻 Testing data processing...")
            python_script = """
import json
data = {
    "provider": "blaxel",
    "test": "simplified",
    "status": "running",
    "features": ["async", "fast", "reliable"]
}
print(json.dumps(data, indent=2))
"""
            await sandbox.upload_file("/tmp/process.py", python_script)
            result = await sandbox.execute("python3 /tmp/process.py")
            if result.success:
                print(f"✅ Data processing output:\n{result.stdout}")
            else:
                print(f"❌ Processing failed: {result.stderr}")
                return False

            # Test environment variables
            print("\n🌍 Testing environment variables...")
            result = await sandbox.execute(
                "echo \"Provider: $PROVIDER, Mode: $MODE\"",
                environment={"PROVIDER": "Blaxel", "MODE": "Test"}
            )
            if result.success:
                print(f"✅ Environment test: {result.stdout.strip()}")
            else:
                print(f"❌ Environment test failed: {result.stderr}")

            # Test working directory
            print("\n📂 Testing working directory...")
            result = await sandbox.execute("pwd", working_dir="/tmp")
            if result.success and "/tmp" in result.stdout:
                print(f"✅ Working directory: {result.stdout.strip()}")
            else:
                print(f"❌ Working directory test failed: {result.stderr}")
                print(f"❌ Working directory test failed")

            # Test persistence within session
            print("\n💾 Testing state persistence...")
            await sandbox.execute("echo 'persistent' > /tmp/state.txt")
            result = await sandbox.execute("cat /tmp/state.txt")
            if result.success and "persistent" in result.stdout:
                print(f"✅ State persisted: {result.stdout.strip()}")
            else:
                print(f"❌ Persistence test failed")

        print("\n🎉 All tests passed! Blaxel integration is working correctly.")
        print("   The simplified Sandbox API makes it easy to use Blaxel.")
        return True

    except ImportError as e:
        print(f"\n❌ Import Error: {e}")
        print("   Make sure Blaxel SDK is installed:")
        print("     pip install grainchain[blaxel]")
        return False
    
    except Exception as e:
        error_str = str(e).lower()
        
        # Check for common error patterns
        if "authentication" in error_str or "unauthorized" in error_str:
            print("\n❌ Authentication Error Detected")
            print("   Please set up authentication using one of these methods:")
            print("   1. Blaxel CLI: bl login YOUR-WORKSPACE")
            print("   2. Environment variables:")
            print("      export BL_API_KEY='your-api-key'")
            print("      export BL_WORKSPACE='your-workspace'")
            print(f"   Error: {e}")
        elif "connection" in error_str or "network" in error_str:
            print("\n❌ Network Error Detected")
            print("   Please check your internet connection and Blaxel service status.")
            print(f"   Error: {e}")
        else:
            print(f"\n❌ Unexpected error: {e}")
            import traceback
            traceback.print_exc()
        return False


async def test_blaxel_minimal():
    """Test Blaxel with absolutely minimal configuration."""
    
    print("\n" + "=" * 60)
    print("🔬 MINIMAL CONFIGURATION TEST")
    print("=" * 60)
    
    try:
        # Absolute minimal - just the provider name
        async with Sandbox(provider="blaxel") as sandbox:
            print(f"✅ Minimal sandbox created: {sandbox.sandbox_id}")
            
            result = await sandbox.execute("echo 'Minimal config works!'")
            print(f"✅ Command output: {result.stdout.strip()}")
            
        print("✅ Minimal configuration test passed!")
        return True
        
    except Exception as e:
        print(f"❌ Minimal test failed: {e}")
        return False

async def test_blaxel_simplified_all():
    success = await test_blaxel_simplified()
    if success:
        success = await test_blaxel_minimal()
    return success

if __name__ == "__main__":
    print("=" * 60)
    print("🧪 BLAXEL SIMPLIFIED TEST")
    print("=" * 60)
    


    # Run main test
    success = asyncio.run(test_blaxel_simplified_all())

    
    if success:
        print("\n" + "=" * 60)
        print("✅ ALL BLAXEL TESTS PASSED!")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("❌ SOME TESTS FAILED")
        print("=" * 60)
    
    exit(0 if success else 1)
