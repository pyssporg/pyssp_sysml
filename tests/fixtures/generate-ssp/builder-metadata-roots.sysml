package Example {
  private import PysspCore::*;
  attribute def GeneratedFmu :> FmuMetadata {
    attribute source = "Generated.fmu";
    attribute implementation = "CoSimulation";
  }
  attribute def PrebuiltFmu :> FmuMetadata {
    attribute source = "nested/Prebuilt.fmu";
    attribute implementation = "CoSimulation";
  }
  part def Generated :> FmuModel { attribute fmu_meta : GeneratedFmu; }
  part def Prebuilt :> FmuModel { attribute fmu_meta : PrebuiltFmu; }
  part def System :> SspModel {
    part generated : Generated;
    part prebuilt : Prebuilt;
  }
}
