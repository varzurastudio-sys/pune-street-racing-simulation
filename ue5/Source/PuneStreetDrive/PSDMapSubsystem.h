#pragma once
#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "PSDMapSubsystem.generated.h"

/** One road between two junctions. Points are centimetres, X = east, Y = south, Z = up. */
struct FPSDEdge
{
	int32 A = 0, B = 0;
	TArray<FVector> P;
	TArray<float> S;          // cumulative length at each point
	float HalfWidth = 300.f, Length = 0.f;
	bool bOneWay = false;
	FString Class, Name;
	FVector At(float Dist, FVector& OutDir) const;
};

/** Loads Content/Data/viman_nagar.json: the same file the browser build uses. */
UCLASS()
class PUNESTREETDRIVE_API UPSDMapSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()
public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	TArray<FVector> Nodes, Circuit;
	TArray<FPSDEdge> Edges;
	TArray<TArray<int32>> Incident;
	TArray<FVector4f> Trees;                 // x, y, 0, scale
	TArray<TPair<FVector, float>> Lamps;     // position, yaw towards the road (degrees)
	TArray<int32> SignalNodes;
	TArray<float> CircuitSpeed;              // cm/s target at each circuit point
	FVector BizFront = FVector::ZeroVector;

	int32 NearestCircuit(const FVector& P, int32 Hint = INDEX_NONE) const;
	FVector CircuitDir(int32 I) const;
	const FPSDEdge* NearestEdge(const FVector& P, float& OutDist, float& OutAlong) const;
	FTransform FreeDriveStart() const;       // left kerb outside 10 Biz Park
	FTransform GridSlot(int32 Slot) const;
	static FVector ToUE(double East, double North, double Z = 0) { return FVector(East * 100.0, -North * 100.0, Z); }
private:
	void BuildSpeedProfile();
};
