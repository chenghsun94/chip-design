module macro_top(input clk, input reset, input din, output reg dout);
    reg data_in;
    wire data_inv;
    (* keep *) custom_inv u_custom(.A(data_in),.Y(data_inv));
    always @(posedge clk)
        if (reset) begin data_in<=1'b0; dout<=1'b0; end
        else begin data_in<=din; dout<=data_inv; end
endmodule
