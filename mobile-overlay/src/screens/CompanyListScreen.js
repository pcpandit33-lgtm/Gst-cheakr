import React, { useEffect, useState, useCallback } from "react";
import { View, Text, FlatList, TouchableOpacity, StyleSheet, RefreshControl } from "react-native";
import { api } from "../services/api";

export default function CompanyListScreen({ onSelect }) {
  const [companies, setCompanies] = useState([]);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const { data } = await api.companies();
      if (!data?.ok) throw new Error(data?.error || "Tally se company list nahi mili.");
      const list = Array.isArray(data.companies) ? data.companies :
        (data.data?.ENVELOPE?.BODY?.DATA?.COLLECTION?.COMPANY || []);
      setCompanies((Array.isArray(list) ? list : [list]).filter(Boolean));
    } catch (e) {
      setError(e.response?.data?.error || e.message);
      setCompanies([]);
    } finally { setLoading(false); }
  }, []);

  useEffect(() => { load(); }, [load]);

  return (
    <View style={styles.container}>
      <Text style={styles.heading}>Apni Companies</Text>
      <TouchableOpacity style={styles.refresh} onPress={load} disabled={loading}>
        <Text style={styles.refreshText}>{loading ? "Loading..." : "Refresh company list"}</Text>
      </TouchableOpacity>
      {error && <Text style={styles.error}>{error}{"\n\n"}TallyPrime khula ho, Connectivity ON ho aur Connection tab me sahi PC URL saved ho.</Text>}
      <FlatList
        data={companies}
        keyExtractor={(c, i) => String(c.name || c.NAME || c) + i}
        refreshControl={<RefreshControl refreshing={loading} onRefresh={load}/>}
        renderItem={({ item }) => {
          const name = item?.name || item?.NAME || item?.$?.NAME || String(item);
          return <TouchableOpacity style={styles.item} onPress={() => onSelect(name)}><Text>{name}</Text></TouchableOpacity>;
        }}
        ListEmptyComponent={!loading && !error ? <Text style={styles.muted}>Tally me loaded company nahi mili.</Text> : null}
      />
    </View>
  );
}
const styles = StyleSheet.create({
  container:{flex:1,backgroundColor:"#f7f7f8",padding:16},
  heading:{fontSize:18,fontWeight:"700",marginBottom:10},
  refresh:{alignSelf:"flex-start",paddingVertical:8,paddingHorizontal:12,backgroundColor:"#dbeafe",borderRadius:8,marginBottom:12},
  refreshText:{color:"#1d4ed8",fontWeight:"600"},
  item:{backgroundColor:"#fff",padding:14,borderRadius:10,marginBottom:8},
  muted:{color:"#888"},
  error:{color:"#b91c1c",marginBottom:12,lineHeight:20}
});
