#include "PSDMapSubsystem.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

using FArr = TArray<TSharedPtr<FJsonValue>>;
static FVector ReadPoint(const TSharedPtr<FJsonValue>& V) { const FArr& A = V->AsArray(); return UPSDMapSubsystem::ToUE(A[0]->AsNumber(), A[1]->AsNumber()); }

FVector FPSDEdge::At(float D, FVector& Dir) const
{
	int32 K = 1; while (K < P.Num() - 1 && S[K] < D) ++K;
	const float L = FMath::Max(1.f, S[K] - S[K - 1]);
	Dir = (P[K] - P[K - 1]).GetSafeNormal();
	return FMath::Lerp(P[K - 1], P[K], FMath::Clamp((D - S[K - 1]) / L, 0.f, 1.f));
}

void UPSDMapSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	FString Text; const FString File = FPaths::ProjectContentDir() / TEXT("Data/viman_nagar.json");
	TSharedPtr<FJsonObject> Root;
	if (!FFileHelper::LoadFileToString(Text, *File) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
	{
		UE_LOG(LogTemp, Error, TEXT("Map data missing or unreadable: %s"), *File); return;
	}
	for (const auto& V : Root->GetArrayField(TEXT("nodes"))) Nodes.Add(ReadPoint(V));
	for (const auto& V : Root->GetArrayField(TEXT("circuit"))) Circuit.Add(ReadPoint(V));
	Incident.SetNum(Nodes.Num());
	for (const auto& V : Root->GetArrayField(TEXT("edges")))
	{
		const TSharedPtr<FJsonObject> O = V->AsObject(); FPSDEdge E;
		E.A = O->GetIntegerField(TEXT("a")); E.B = O->GetIntegerField(TEXT("b")); E.HalfWidth = O->GetNumberField(TEXT("w")) * 100.f;
		E.bOneWay = O->GetIntegerField(TEXT("o")) != 0; E.Class = O->GetStringField(TEXT("c")); E.Name = O->GetStringField(TEXT("n"));
		for (const auto& Q : O->GetArrayField(TEXT("p"))) { E.P.Add(ReadPoint(Q)); E.S.Add(E.P.Num() == 1 ? 0.f : E.S.Last() + FVector::Dist(E.P.Last(), E.P[E.P.Num() - 2])); }
		E.Length = E.S.Last(); const int32 I = Edges.Add(E); Incident[E.A].Add(I); Incident[E.B].Add(I);
	}
	for (const auto& V : Root->GetArrayField(TEXT("trees"))) { const FArr& A = V->AsArray(); const FVector P = ReadPoint(V); Trees.Add(FVector4f(P.X, P.Y, A.Num() > 3 ? A[3]->AsNumber() * 100.f : 0.f, A[2]->AsNumber())); }
	for (const auto& V : Root->GetArrayField(TEXT("lamps"))) { const FArr& A = V->AsArray(); Lamps.Emplace(ReadPoint(V), -FMath::RadiansToDegrees(A[2]->AsNumber())); }
	for (const auto& V : Root->GetArrayField(TEXT("signals"))) SignalNodes.Add(V->AsArray()[0]->AsNumber());
	const FArr& Biz = Root->GetObjectField(TEXT("biz"))->GetArrayField(TEXT("p")); BizFront = (ReadPoint(Biz[0]) + ReadPoint(Biz[3])) * 0.5;   // polygon starts at the south-east corner, ends at the south-west
	if (ReadPoint(Biz[1]).Y > BizFront.Y) BizFront = (ReadPoint(Biz[0]) + ReadPoint(Biz[1])) * 0.5;
	BuildSpeedProfile();
	UE_LOG(LogTemp, Display, TEXT("Map: %d roads, %d junctions, circuit of %d points"), Edges.Num(), Nodes.Num(), Circuit.Num());
}

FVector UPSDMapSubsystem::CircuitDir(int32 I) const { const int32 N = Circuit.Num(); return (Circuit[(I + 1) % N] - Circuit[(I + N - 1) % N]).GetSafeNormal(); }

int32 UPSDMapSubsystem::NearestCircuit(const FVector& P, int32 Hint) const
{
	const int32 N = Circuit.Num(); int32 Best = 0; double D = TNumericLimits<double>::Max();
	const int32 From = Hint == INDEX_NONE ? 0 : Hint - 12, To = Hint == INDEX_NONE ? N : Hint + 25;
	for (int32 K = From; K < To; ++K) { const int32 I = (K + N) % N; const double Q = FVector::DistSquared2D(P, Circuit[I]); if (Q < D) { D = Q; Best = I; } }
	return Best;
}

const FPSDEdge* UPSDMapSubsystem::NearestEdge(const FVector& P, float& OutDist, float& OutAlong) const
{
	const FPSDEdge* Best = nullptr; OutDist = TNumericLimits<float>::Max();
	for (const FPSDEdge& E : Edges) for (int32 K = 1; K < E.P.Num(); ++K)
	{
		const FVector Q = FMath::ClosestPointOnSegment(FVector(P.X, P.Y, 0), E.P[K - 1], E.P[K]); const float D = FVector::Dist2D(P, Q);
		if (D < OutDist) { OutDist = D; OutAlong = E.S[K - 1] + FVector::Dist(E.P[K - 1], Q); Best = &E; }
	}
	return Best;
}

FTransform UPSDMapSubsystem::FreeDriveStart() const
{
	const FPSDEdge* Best = nullptr; float BestS = 0, BestD = TNumericLimits<float>::Max();
	for (const FPSDEdge& E : Edges) if (E.Class == TEXT("tertiary")) for (float S = 0; S < E.Length; S += 100) { FVector D; const float Q = FVector::Dist2D(E.At(S, D), BizFront); if (Q < BestD) { BestD = Q; Best = &E; BestS = S; } }
	if (!Best) return FTransform(FVector(0, 0, 60));
	FVector Dir; const FVector P = Best->At(BestS, Dir); if (Dir.X < 0) Dir = -Dir;             // eastbound
	const FVector Left(Dir.Y, -Dir.X, 0);                                                      // UE: +Y is right of +X
	return FTransform(Dir.Rotation(), P + Left * (Best->HalfWidth - 125.f) + FVector(0, 0, 30));
}

FTransform UPSDMapSubsystem::GridSlot(int32 Slot) const
{
	const int32 N = Circuit.Num(), I = (N - 3 - Slot * 2 + N) % N; const FVector D = CircuitDir(I), Left(D.Y, -D.X, 0);
	return FTransform(D.Rotation(), Circuit[I] + Left * (Slot % 2 ? 150.f : -150.f) + FVector(0, 0, 30));
}

void UPSDMapSubsystem::BuildSpeedProfile()
{
	const int32 N = Circuit.Num(); CircuitSpeed.SetNum(N); if (N < 8) return;
	for (int32 I = 0; I < N; ++I)
	{
		const FVector A = Circuit[(I + N - 4) % N], B = Circuit[I], C = Circuit[(I + 4) % N];
		const double Turn = FMath::Acos(FMath::Clamp(FVector::DotProduct((B - A).GetSafeNormal(), (C - B).GetSafeNormal()), -1.0, 1.0)), Curv = Turn / FMath::Max(1.0, FVector::Dist(A, C) * 0.5);
		CircuitSpeed[I] = FMath::Clamp(FMath::Sqrt(700.0 / FMath::Max(Curv, 1e-7)), 450.0, 4400.0);   // 0.71 g
	}
	for (int32 R = 0; R < 2; ++R) for (int32 I = N - 1; I >= 0; --I) { const int32 J = (I + 1) % N; CircuitSpeed[I] = FMath::Min(CircuitSpeed[I], FMath::Sqrt(FMath::Square(CircuitSpeed[J]) + 2.f * 600.f * FVector::Dist(Circuit[I], Circuit[J]))); }
}
