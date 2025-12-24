`timescale 1ns/1ps
module rc5_enc_16bit (
    input clock,              // Positive edge-triggered clock
    input reset,              // Asynchronous active low reset
    input enc_start,          // When HIGH, encryption begins
    input [15:0] p,          // Plaintext input
    output reg [15:0] c,     // Ciphertext output
    output reg enc_done      // When HIGH, indicates the stable ciphertext output
);

    // FSM states
    localparam IDLE     = 3'b000;
    localparam KEY_GEN  = 3'b001;
    localparam INIT     = 3'b010;
    localparam ROUND1   = 3'b011;
    localparam ROUND2   = 3'b100;
    localparam DONE     = 3'b101;
    
    reg [2:0] state, next_state;
    
    // Internal signals for RC5
    reg [7:0] A, B;  // 8-bit registers for plaintext halves
    reg [7:0] A_next, B_next;
    
    // S-box key array - need 6 keys for 2 rounds: S[0] through S[5]
    reg [7:0] S [0:5];
    reg [2:0] key_count;  // Counter for key generation (0 to 5)
    
    // CA module signals
    wire [7:0] CA_out;
    reg CA_enable;
    
    // Instantiate CA_8bit module for key generation
    CA_8bit ca_inst (
        .clock(clock),
        .reset(reset),
        .CA_seed(8'hFF),
        .CA_out(CA_out)
    );
    
    // Rotation function (left rotate)
    function [7:0] rotate_left;
        input [7:0] value;
        input [7:0] amount;
        reg [7:0] rot_amount;
        begin
            rot_amount = amount[2:0];  // Use only lower 3 bits for 8-bit rotation
            rotate_left = (value << rot_amount) | (value >> (8 - rot_amount));
        end
    endfunction
    
    // FSM state register
    always @(posedge clock or negedge reset) begin
        if (!reset) begin
            state <= IDLE;
        end else begin
            state <= next_state;
        end
    end
    
    // FSM next state logic
    always @(*) begin
        next_state = state;
        case (state)
            IDLE: begin
                if (enc_start)
                    next_state = KEY_GEN;
            end
            
            KEY_GEN: begin
                if (key_count == 3'd5)  // Generated all 6 keys
                    next_state = INIT;
            end
            
            INIT: begin
                next_state = ROUND1;
            end
            
            ROUND1: begin
                next_state = ROUND2;
            end
            
            ROUND2: begin
                next_state = DONE;
            end
            
            DONE: begin
                next_state = IDLE;
            end
            
            default: next_state = IDLE;
        endcase
    end
    
    // Key generation counter
    always @(posedge clock or negedge reset) begin
        if (!reset) begin
            key_count <= 3'd0;
        end else begin
            if (state == KEY_GEN) begin
                key_count <= key_count + 1;
            end else begin
                key_count <= 3'd0;
            end
        end
    end
    
    // Store generated keys in S-box array
    always @(posedge clock or negedge reset) begin
        if (!reset) begin
            S[0] <= 8'h00;
            S[1] <= 8'h00;
            S[2] <= 8'h00;
            S[3] <= 8'h00;
            S[4] <= 8'h00;
            S[5] <= 8'h00;
        end else begin
            if (state == KEY_GEN) begin
                case (key_count)
                    3'd0: S[0] <= CA_out;
                    3'd1: S[1] <= CA_out;
                    3'd2: S[2] <= CA_out;
                    3'd3: S[3] <= CA_out;
                    3'd4: S[4] <= CA_out;
                    3'd5: S[5] <= CA_out;
                endcase
            end
        end
    end
    
    // RC5 encryption datapath
    always @(posedge clock or negedge reset) begin
        if (!reset) begin
            A <= 8'h00;
            B <= 8'h00;
            c <= 16'h0000;
            enc_done <= 1'b0;
        end else begin
            case (state)
                IDLE: begin
                    enc_done <= 1'b0;
                    if (enc_start) begin
                        // Load plaintext
                        A <= p[15:8];  // MSB 8 bits
                        B <= p[7:0];   // LSB 8 bits
                    end
                end
                
                INIT: begin
                    // A = A + S[0], B = B + S[1]
                    A <= A + S[0];
                    B <= B + S[1];
                end
                
                ROUND1: begin
                    // First round (i=1)
                    // A = ((A XOR B) <<< B) + S[2]
                    // B = ((B XOR A) <<< A) + S[3]
                    A <= rotate_left(A ^ B, B) + S[2];
                    B <= rotate_left(B ^ A, A) + S[3];
                end
                
                ROUND2: begin
                    // Second round (i=2)
                    // A = ((A XOR B) <<< B) + S[4]
                    // B = ((B XOR A) <<< A) + S[5]
                    A <= rotate_left(A ^ B, B) + S[4];
                    B <= rotate_left(B ^ A, A) + S[5];
                end
                
                DONE: begin
                    // Output ciphertext C = {A, B}
                    c <= {A, B};
                    enc_done <= 1'b1;
                end
            endcase
        end
    end

endmodule
