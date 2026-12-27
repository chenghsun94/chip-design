// Functional model for simulation; implementation comes from custom GDS.
module compact_inv(input A, output Y);
  assign Y = ~A;
endmodule
