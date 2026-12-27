// Example of a small, repository-owned synchronous RTL design.
module counter (
    input  wire        clk,
    input  wire        reset,
    input  wire        enable,
    output reg  [15:0] count
);
    always @(posedge clk) begin
        if (reset)
            count <= 16'b0;
        else if (enable)
            count <= count + 16'd1;
    end
endmodule
