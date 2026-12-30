using UnrealBuildTool;
public class PuneStreetDrive : ModuleRules
{
	public PuneStreetDrive(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "ChaosVehicles", "PhysicsCore", "Json" });
	}
}
