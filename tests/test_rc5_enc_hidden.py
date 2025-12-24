import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from cocotb.types import LogicArray

@cocotb.test()
async def test_rc5_encryption_basic(dut):
    """Test basic RC5 encryption with CA key generation"""
    
    # Create clock
    clock = Clock(dut.clock, 10, units="ns")
    cocotb.start_soon(clock.start())
    
    # Reset
    dut.reset.value = 0
    dut.enc_start.value = 0
    dut.p.value = 0
    await Timer(20, units="ns")
    dut.reset.value = 1
    await RisingEdge(dut.clock)
    
    # Test Case 1: Basic encryption
    dut.p.value = 0xFFFF
    dut.enc_start.value = 1
    await RisingEdge(dut.clock)
    dut.enc_start.value = 0
    
    # Wait for encryption to complete (KEY_GEN -> INIT -> ROUND1 -> ROUND2 -> DONE)
    # KEY_GEN takes 6 cycles, then INIT, ROUND1, ROUND2, DONE
    timeout = 0
    while dut.enc_done.value == 0 and timeout < 50:
        await RisingEdge(dut.clock)
        timeout += 1
    
    assert dut.enc_done.value == 1, f"enc_done should be HIGH after encryption"
    
    # Check that ciphertext is not same as plaintext
    assert dut.c.value != 0xFFFF, f"Ciphertext should be different from plaintext"
    
    # Log the output for debugging
    dut._log.info(f"Plaintext: 0x{0xFFFF:04X}, Ciphertext: 0x{int(dut.c.value):04X}")


@cocotb.test()
async def test_rc5_encryption_zeros(dut):
    """Test RC5 encryption with all zeros"""
    
    # Create clock
    clock = Clock(dut.clock, 10, units="ns")
    cocotb.start_soon(clock.start())
    
    # Reset
    dut.reset.value = 0
    dut.enc_start.value = 0
    dut.p.value = 0
    await Timer(20, units="ns")
    dut.reset.value = 1
    await RisingEdge(dut.clock)
    
    # Test with zeros
    dut.p.value = 0x0000
    dut.enc_start.value = 1
    await RisingEdge(dut.clock)
    dut.enc_start.value = 0
    
    # Wait for encryption to complete
    timeout = 0
    while dut.enc_done.value == 0 and timeout < 50:
        await RisingEdge(dut.clock)
        timeout += 1
    
    assert dut.enc_done.value == 1, f"enc_done should be HIGH after encryption"
    
    # Ciphertext should not be zero (due to key addition)
    dut._log.info(f"Plaintext: 0x0000, Ciphertext: 0x{int(dut.c.value):04X}")


@cocotb.test()
async def test_rc5_encryption_pattern(dut):
    """Test RC5 encryption with pattern"""
    
    # Create clock
    clock = Clock(dut.clock, 10, units="ns")
    cocotb.start_soon(clock.start())
    
    # Reset
    dut.reset.value = 0
    dut.enc_start.value = 0
    dut.p.value = 0
    await Timer(20, units="ns")
    dut.reset.value = 1
    await RisingEdge(dut.clock)
    
    # Test with pattern
    dut.p.value = 0xAA55
    dut.enc_start.value = 1
    await RisingEdge(dut.clock)
    dut.enc_start.value = 0
    
    # Wait for encryption to complete
    timeout = 0
    while dut.enc_done.value == 0 and timeout < 50:
        await RisingEdge(dut.clock)
        timeout += 1
    
    assert dut.enc_done.value == 1, f"enc_done should be HIGH after encryption"
    assert dut.c.value != 0xAA55, f"Ciphertext should be different from plaintext"
    
    dut._log.info(f"Plaintext: 0xAA55, Ciphertext: 0x{int(dut.c.value):04X}")


@cocotb.test()
async def test_multiple_encryptions(dut):
    """Test multiple sequential encryptions"""
    
    # Create clock
    clock = Clock(dut.clock, 10, units="ns")
    cocotb.start_soon(clock.start())
    
    # Reset
    dut.reset.value = 0
    dut.enc_start.value = 0
    dut.p.value = 0
    await Timer(20, units="ns")
    dut.reset.value = 1
    await RisingEdge(dut.clock)
    
    plaintexts = [0x1234, 0x5678, 0xABCD]
    ciphertexts = []
    
    for pt in plaintexts:
        dut.p.value = pt
        dut.enc_start.value = 1
        await RisingEdge(dut.clock)
        dut.enc_start.value = 0
        
        # Wait for encryption to complete
        timeout = 0
        while dut.enc_done.value == 0 and timeout < 50:
            await RisingEdge(dut.clock)
            timeout += 1
        
        assert dut.enc_done.value == 1, f"enc_done should be HIGH for plaintext 0x{pt:04X}"
        ct = int(dut.c.value)
        ciphertexts.append(ct)
        dut._log.info(f"Plaintext: 0x{pt:04X}, Ciphertext: 0x{ct:04X}")
        
        # Wait for FSM to return to IDLE
        await RisingEdge(dut.clock)
    
    # All ciphertexts should be different
    assert len(set(ciphertexts)) == len(ciphertexts), "All ciphertexts should be different"


@cocotb.test()
async def test_ca_key_generation(dut):
    """Test that CA module generates keys correctly"""
    
    # Create clock
    clock = Clock(dut.clock, 10, units="ns")
    cocotb.start_soon(clock.start())
    
    # Reset
    dut.reset.value = 0
    await Timer(20, units="ns")
    dut.reset.value = 1
    await RisingEdge(dut.clock)
    
    # CA should be initialized to 0xFF after reset
    # After first clock, it should change
    await RisingEdge(dut.clock)
    
    # Start encryption to trigger key generation
    dut.p.value = 0x0000
    dut.enc_start.value = 1
    await RisingEdge(dut.clock)
    dut.enc_start.value = 0
    
    # Wait for completion
    timeout = 0
    while dut.enc_done.value == 0 and timeout < 50:
        await RisingEdge(dut.clock)
        timeout += 1
    
    assert timeout < 50, "Encryption should complete within reasonable time"


@cocotb.test()
async def test_enc_done_timing(dut):
    """Test that enc_done signal timing is correct"""
    
    # Create clock
    clock = Clock(dut.clock, 10, units="ns")
    cocotb.start_soon(clock.start())
    
    # Reset
    dut.reset.value = 0
    dut.enc_start.value = 0
    dut.p.value = 0
    await Timer(20, units="ns")
    dut.reset.value = 1
    await RisingEdge(dut.clock)
    
    # enc_done should be LOW initially
    assert dut.enc_done.value == 0, "enc_done should be LOW initially"
    
    # Start encryption
    dut.p.value = 0x1234
    dut.enc_start.value = 1
    await RisingEdge(dut.clock)
    dut.enc_start.value = 0
    
    # enc_done should remain LOW during encryption
    for _ in range(5):
        assert dut.enc_done.value == 0, "enc_done should be LOW during encryption"
        await RisingEdge(dut.clock)
    
    # Wait for completion
    timeout = 0
    while dut.enc_done.value == 0 and timeout < 50:
        await RisingEdge(dut.clock)
        timeout += 1
    
    # enc_done should be HIGH when done
    assert dut.enc_done.value == 1, "enc_done should be HIGH when encryption completes"


@cocotb.test()
async def test_reset_behavior(dut):
    """Test that reset properly initializes the system"""
    
    # Create clock
    clock = Clock(dut.clock, 10, units="ns")
    cocotb.start_soon(clock.start())
    
    # Apply reset
    dut.reset.value = 0
    dut.enc_start.value = 0
    dut.p.value = 0xFFFF
    await Timer(30, units="ns")
    
    # Release reset
    dut.reset.value = 1
    await RisingEdge(dut.clock)
    
    # enc_done should be LOW after reset
    assert dut.enc_done.value == 0, "enc_done should be LOW after reset"
    
    # Output should be zero after reset
    assert dut.c.value == 0, "Ciphertext output should be zero after reset"


# ✅ CRITICAL: Pytest wrapper function
def test_rc5_enc_hidden_runner():
    import os
    from pathlib import Path
    from cocotb_tools.runner import get_runner
    
    sim = os.getenv("SIM", "icarus")
    proj_path = Path(__file__).resolve().parent.parent
    
    # List all Verilog source files - Note: sources/ not rtl/!
    sources = [
        proj_path / "sources/rc5_enc_16bit.sv",
        proj_path / "sources/CA_8bit.sv",
    ]
    
    runner = get_runner(sim)
    runner.build(
        sources=sources,
        hdl_toplevel="rc5_enc_16bit",
        always=True,
    )
    
    runner.test(
        hdl_toplevel="rc5_enc_16bit",
        test_module="test_rc5_enc_hidden"
    )

