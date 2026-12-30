#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PSDTraffic.generated.h"
class UPSDMapSubsystem; class UStaticMesh; class UHierarchicalInstancedStaticMeshComponent;
/** Kinematic left-hand traffic on the road graph, plus instanced street trees. */
UCLASS()
class APSDTraffic : public AActor
{
	GENERATED_BODY()
public:
	APSDTraffic(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; void SetActive(bool bOn);
	UPROPERTY(EditAnywhere) int32 MaxVehicles = 55;
private:
	struct FAgent { int32 Kind = 0, Edge = 0, Dir = 1; float S = 0, V = 0, VMax = 900, Lane = 0, Wait = 0, Shift = 0; int32 Lock = INDEX_NONE, LockEdge = INDEX_NONE; FVector P; float Yaw = 0; TWeakObjectPtr<class AStaticMeshActor> Actor; };
	bool Spawn(const FVector& Around, bool bFirst); bool Next(FAgent& A) const; FVector Lane(const FAgent& A, float S, FVector& Dir) const; bool RedAhead(const FAgent& A, float& Stop) const;
	TArray<FAgent> Agents; bool bActive = false; UPROPERTY() TObjectPtr<UPSDMapSubsystem> Map; UPROPERTY() TArray<TObjectPtr<UStaticMesh>> Meshes; UPROPERTY() TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Leaves; UPROPERTY() TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Trunks;
};
