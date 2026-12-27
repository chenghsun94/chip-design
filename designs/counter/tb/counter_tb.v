`timescale 1ns/1ps
module counter_tb;
    reg clk=0, reset=1, enable=0;
    wire [15:0] count;
    counter dut(.clk(clk), .reset(reset), .enable(enable), .count(count));
    always #5 clk=~clk;
    initial begin
        @(negedge clk); if (count !== 16'd0) $fatal(1, "reset");
        reset=0; enable=1;
        repeat (4) @(negedge clk);
        if (count !== 16'd4) $fatal(1, "increment");
        enable=0;
        repeat (2) @(negedge clk);
        if (count !== 16'd4) $fatal(1, "hold");
        reset=1;
        @(negedge clk); if (count !== 16'd0) $fatal(1, "reset again");
        $display("counter test passed");
        $finish;
    end
endmodule
