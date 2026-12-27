// Functional simulation model only; do not synthesize in place of the macro.
module custom_inv(input A, output Y);
    assign Y = ~A;
endmodule
