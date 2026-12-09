package FlatConnectorMixed {
  port def ScalarSignal {
    attribute value : Real;
  }

  port def BusSignal {
    attribute member : Real;
  }

  part def Source {
    out port sig : ScalarSignal;
    out port bus : BusSignal;
  }

  part def Sink {
    in port sigIn : ScalarSignal;
    in port busIn : BusSignal;
  }

  part def System {
    part src : Source;
    part dst : Sink;

    connect src.sig to dst.sigIn;
    connect src.bus to dst.busIn;
  }
}
