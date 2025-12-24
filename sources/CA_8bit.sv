`timescale 1ns/1ps
module CA_8bit (
    input clock,              // 1-bit Clock input
    input reset,              // 1-bit asynchronous active LOW reset
    input [7:0] CA_seed,      // 8-bit CA seed
    output reg [7:0] CA_out   // 8-bit CA output
);

    wire [7:0] next_CA;
    
    // Rule 90: x(i) = x(i-1) XOR x(i+1)
    // Rule 150: x(i) = x(i-1) XOR x(i) XOR x(i+1)
    
    // Apply rules from MSB (bit 7) to LSB (bit 0): R90, R90, R150, R90, R150, R90, R150, R90
    
    // Bit 7 (MSB) - Rule 90: x(7) = x(6) XOR x(8), but x(8) is out of range, so treat as 0
    assign next_CA[7] = CA_out[6] ^ 1'b0;
    
    // Bit 6 - Rule 90: x(6) = x(5) XOR x(7)
    assign next_CA[6] = CA_out[5] ^ CA_out[7];
    
    // Bit 5 - Rule 150: x(5) = x(4) XOR x(5) XOR x(6)
    assign next_CA[5] = CA_out[4] ^ CA_out[5] ^ CA_out[6];
    
    // Bit 4 - Rule 90: x(4) = x(3) XOR x(5)
    assign next_CA[4] = CA_out[3] ^ CA_out[5];
    
    // Bit 3 - Rule 150: x(3) = x(2) XOR x(3) XOR x(4)
    assign next_CA[3] = CA_out[2] ^ CA_out[3] ^ CA_out[4];
    
    // Bit 2 - Rule 90: x(2) = x(1) XOR x(3)
    assign next_CA[2] = CA_out[1] ^ CA_out[3];
    
    // Bit 1 - Rule 150: x(1) = x(0) XOR x(1) XOR x(2)
    assign next_CA[1] = CA_out[0] ^ CA_out[1] ^ CA_out[2];
    
    // Bit 0 (LSB) - Rule 90: x(0) = x(-1) XOR x(1), but x(-1) is out of range, so treat as 0
    assign next_CA[0] = 1'b0 ^ CA_out[1];
    
    always @(posedge clock or negedge reset) begin
        if (!reset) begin
            CA_out <= 8'hFF;  // Initialize to 0xFF on active-LOW reset
        end else begin
            CA_out <= next_CA;  // Update all 8 bits simultaneously
        end
    end

endmodule

