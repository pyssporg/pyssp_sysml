package FlatConnectorValueArray {
  port def ArraySignal {
    attribute value[3] : Real;
  }

  part def Source {
    out port p : ArraySignal;
  }

  part def Sink {
    in port pIn : ArraySignal;
  }

  part def System {
    part src : Source;
    part dst : Sink;

    connect src.p to dst.pIn;
  }
}
