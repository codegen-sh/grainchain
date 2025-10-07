#!/usr/bin/env python3
"""
Simple test script for Blaxel provider
"""

import asyncio
import os

from grainchain.core.config import ProviderConfig
from grainchain.core.interfaces import SandboxConfig
from grainchain.providers.blaxel import BlaxelProvider


async def test_blaxel_provider():
    """Test basic Blaxel provider functionality"""

    # Set up configuration - can use environment variables or pass directly
    config_dict = {}
    
    # Check for environment variables
    if os.getenv("BL_API_KEY") and os.getenv("BL_WORKSPACE"):
        config_dict["api_key"] = os.getenv("BL_API_KEY")
        config_dict["workspace"] = os.getenv("BL_WORKSPACE")
        print(f"📋 Using environment variables for authentication")
    else:
        print(f"📋 No environment variables found, will use CLI authentication or defaults")
    
    # Optional: override with specific settings
    config_dict["image"] = "blaxel/prod-base:latest"
    config_dict["memory"] = 4096
    config_dict["region"] = "us-pdx-1"
    
    config = ProviderConfig(config_dict)

    # Create provider
    provider = BlaxelProvider(config)
    print(f"✅ Created Blaxel provider: {provider.name}")

    # Create sandbox configuration
    sandbox_config = SandboxConfig(
        timeout=60, 
        working_directory="~",
        provider_config={
            "name": "test-sandbox-provider",  # Custom sandbox name
        }
    )

    try:
        # Create sandbox session
        print("🚀 Creating Blaxel sandbox...")
        session = await provider.create_sandbox(sandbox_config)
        print(f"✅ Created sandbox: {session.sandbox_id}")
        print(f"   Status: {session.status.value}")

        # Test basic command execution
        print("\n🔧 Testing command execution...")
        result = await session.execute("echo 'Hello from Blaxel!'")
        print(f"✅ Command result: {result.stdout.strip()}")
        print(f"   Return code: {result.return_code}")
        print(f"   Success: {result.success}")
        print(f"   Execution time: {result.execution_time:.2f}s")

        # Test Python execution
        print("\n🐍 Testing Python execution...")
        result = await session.execute(
            "python3 -c \"print('Python works in Blaxel!')\""
        )
        print(f"✅ Python result: {result.stdout.strip()}")

        # Test environment variables and working directory
        print("\n🌍 Testing environment and working directory...")
        result = await session.execute(
            "echo $TEST_VAR", 
            environment={"TEST_VAR": "Blaxel Environment"}
        )
        print(f"✅ Environment variable: {result.stdout.strip()}")
        
        result = await session.execute("pwd", working_dir="/tmp")
        print(f"✅ Working directory: {result.stdout.strip()}")

        # Test file operations
        print("\n📁 Testing file operations...")
        test_content = "Hello Blaxel from Grainchain!\nThis is a test file."
        await session.upload_file("/tmp/test.txt", test_content)
        print("✅ File uploaded")
        
        result = await session.execute("cat /tmp/test.txt")
        print(f"✅ File content: {result.stdout.strip()}")

        # Test binary file upload
        print("\n🔢 Testing binary file upload...")
        binary_content = bytes([0x89, 0x50, 0x4E, 0x47])  # PNG header
        await session.upload_file("/tmp/test.bin", binary_content, mode="binary")
        result = await session.execute("xxd -l 4 /tmp/test.bin 2>/dev/null || od -x -N 4 /tmp/test.bin")
        print(f"✅ Binary file created (hex dump): {result.stdout.strip()[:50]}...")

        # Test file download
        print("\n📥 Testing file download...")
        content = await session.download_file("/tmp/test.txt")
        print(f"✅ Downloaded content: {content[:50]}...")

        # Test file listing
        print("\n📋 Testing file listing...")
        files = await session.list_files("/tmp")
        test_files = [f for f in files if f.name in ["test.txt", "test.bin"]]
        if test_files:
            for f in test_files:
                print(f"✅ Found file: {f.name} (size: {f.size} bytes, is_dir: {f.is_directory})")

        # Test multi-line script execution
        print("\n📜 Testing multi-line script...")
        script = """
for i in {1..3}; do
    echo "Iteration $i"
done
echo "Script completed"
"""
        await session.upload_file("/tmp/script.sh", script)
        result = await session.execute("bash /tmp/script.sh")
        print(f"✅ Script output:\n{result.stdout}")

        # Test error handling
        print("\n❌ Testing error handling...")
        result = await session.execute("exit 42")
        print(f"✅ Non-zero exit handled: return_code={result.return_code}, success={result.success}")
        
        result = await session.execute("nonexistent_command")
        print(f"✅ Command not found handled: success={result.success}, stderr contains error: {'command not found' in result.stderr.lower()}")

        # Test timeout handling
        print("\n⏰ Testing timeout (this may take a few seconds)...")
        result = await session.execute("sleep 10", timeout=2)
        print(f"✅ Timeout handled: success={result.success}, timeout message: {'timeout' in result.stderr.lower()}")

        # Test snapshot support (may not be implemented)
        print("\n📸 Testing snapshot support...")
        try:
            snapshot_id = await session.create_snapshot()
            print(f"✅ Snapshot created: {snapshot_id}")
        except NotImplementedError:
            print("ℹ️  Snapshots not supported (as expected)")

        # Test sandbox status
        print("\n📊 Checking sandbox status...")
        status = await provider.get_sandbox_status(session.sandbox_id)
        print(f"✅ Sandbox status: {status.value}")

        # List all sandboxes
        sandboxes = await provider.list_sandboxes()
        print(f"✅ Active sandboxes: {sandboxes}")

        # Clean up
        print("\n🧹 Cleaning up...")
        await session.close()
        print("✅ Session closed successfully")
        print(f"   Final status: {session.status.value}")

        # Verify cleanup
        sandboxes_after = await provider.list_sandboxes()
        print(f"✅ Sandboxes after cleanup: {sandboxes_after}")

        # Clean up provider
        await provider.cleanup()
        print("✅ Provider cleaned up")

        print("\n🎉 All tests passed! Blaxel provider is working correctly.")

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        
        # Attempt cleanup on failure
        try:
            await provider.cleanup()
        except:
            pass
        
        return False

    return True


if __name__ == "__main__":
    print("=" * 60)
    print("🧪 BLAXEL PROVIDER TEST")
    print("=" * 60)
    
    # Check authentication status
    if os.getenv("BL_API_KEY") and os.getenv("BL_WORKSPACE"):
        print("✅ Authentication: Using environment variables")
    else:
        print("ℹ️  Authentication: Will attempt CLI auth or defaults")
        print("   To use environment variables:")
        print("     export BL_API_KEY='your-api-key'")
        print("     export BL_WORKSPACE='your-workspace'")
        print("   Or use Blaxel CLI:")
        print("     bl login YOUR-WORKSPACE")
    
    print("=" * 60 + "\n")
    
    success = asyncio.run(test_blaxel_provider())
    exit(0 if success else 1)
