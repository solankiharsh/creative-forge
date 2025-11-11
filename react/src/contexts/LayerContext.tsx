import React, { createContext, useContext, useReducer, ReactNode } from 'react';

// Layer types (moved from composer components)
export interface Layer {
    id: string;
    type: 'text' | 'image' | 'shape' | 'background';
    name: string;
    visible: boolean;
    locked: boolean;
    opacity: number;
    zIndex: number;
    data: any;
    parentId?: string;
}

export interface LayerGroup {
    id: string;
    name: string;
    layers: string[];
    collapsed: boolean;
}

interface LayerState {
    layers: Layer[];
    selectedLayers: string[];
    layerGroups: LayerGroup[];
    nextLayerId: number;
}

type LayerAction =
    | { type: 'CREATE_LAYER'; payload: { type: Layer['type']; name: string; data: any } }
    | { type: 'UPDATE_LAYER'; payload: { id: string; updates: Partial<Layer> } }
    | { type: 'DELETE_LAYER'; payload: { id: string } }
    | { type: 'SELECT_LAYER'; payload: { id: string; multiSelect?: boolean } }
    | { type: 'REORDER_LAYER'; payload: { id: string; newIndex: number } }
    | { type: 'GROUP_LAYERS'; payload: { layerIds: string[]; groupName: string } }
    | { type: 'UNGROUP_LAYERS'; payload: { groupId: string } }
    | { type: 'CLEAR_SELECTION' }
    | { type: 'LOAD_LAYERS'; payload: { layers: Layer[] } };

const initialState: LayerState = {
    layers: [],
    selectedLayers: [],
    layerGroups: [],
    nextLayerId: 1
};

function layerReducer(state: LayerState, action: LayerAction): LayerState {
    switch (action.type) {
        case 'CREATE_LAYER': {
            const newLayer: Layer = {
                id: `layer_${state.nextLayerId}`,
                type: action.payload.type,
                name: action.payload.name,
                visible: true,
                locked: false,
                opacity: 1,
                zIndex: state.layers.length,
                data: action.payload.data
            };

            return {
                ...state,
                layers: [...state.layers, newLayer],
                nextLayerId: state.nextLayerId + 1
            };
        }

        case 'UPDATE_LAYER': {
            return {
                ...state,
                layers: state.layers.map(layer =>
                    layer.id === action.payload.id
                        ? { ...layer, ...action.payload.updates }
                        : layer
                )
            };
        }

        case 'DELETE_LAYER': {
            return {
                ...state,
                layers: state.layers.filter(layer => layer.id !== action.payload.id),
                selectedLayers: state.selectedLayers.filter(id => id !== action.payload.id)
            };
        }

        case 'SELECT_LAYER': {
            if (action.payload.multiSelect) {
                const isSelected = state.selectedLayers.includes(action.payload.id);
                return {
                    ...state,
                    selectedLayers: isSelected
                        ? state.selectedLayers.filter(id => id !== action.payload.id)
                        : [...state.selectedLayers, action.payload.id]
                };
            } else {
                return {
                    ...state,
                    selectedLayers: [action.payload.id]
                };
            }
        }

        case 'REORDER_LAYER': {
            const { id, newIndex } = action.payload;
            const layers = [...state.layers];
            const currentIndex = layers.findIndex(layer => layer.id === id);

            if (currentIndex === -1) return state;

            const [movedLayer] = layers.splice(currentIndex, 1);
            layers.splice(newIndex, 0, movedLayer);

            // Update zIndex for all layers
            const updatedLayers = layers.map((layer, index) => ({
                ...layer,
                zIndex: index
            }));

            return {
                ...state,
                layers: updatedLayers
            };
        }

        case 'GROUP_LAYERS': {
            const { layerIds, groupName } = action.payload;
            const groupId = `group_${Date.now()}`;

            const newGroup: LayerGroup = {
                id: groupId,
                name: groupName,
                layers: layerIds,
                collapsed: false
            };

            // Update layers to have parentId
            const updatedLayers = state.layers.map(layer =>
                layerIds.includes(layer.id)
                    ? { ...layer, parentId: groupId }
                    : layer
            );

            return {
                ...state,
                layers: updatedLayers,
                layerGroups: [...state.layerGroups, newGroup]
            };
        }

        case 'UNGROUP_LAYERS': {
            const { groupId } = action.payload;

            // Remove parentId from layers in this group
            const updatedLayers = state.layers.map(layer =>
                layer.parentId === groupId
                    ? { ...layer, parentId: undefined }
                    : layer
            );

            return {
                ...state,
                layers: updatedLayers,
                layerGroups: state.layerGroups.filter(group => group.id !== groupId)
            };
        }

        case 'CLEAR_SELECTION': {
            return {
                ...state,
                selectedLayers: []
            };
        }

        case 'LOAD_LAYERS': {
            return {
                ...state,
                layers: action.payload.layers
            };
        }

        default:
            return state;
    }
}

interface LayerContextType {
    state: LayerState;
    createLayer: (type: Layer['type'], name: string, data: any) => void;
    updateLayer: (id: string, updates: Partial<Layer>) => void;
    deleteLayer: (id: string) => void;
    selectLayer: (id: string, multiSelect?: boolean) => void;
    reorderLayer: (id: string, newIndex: number) => void;
    groupLayers: (layerIds: string[], groupName: string) => void;
    ungroupLayers: (groupId: string) => void;
    clearSelection: () => void;
    loadLayers: (layers: Layer[]) => void;
}

const LayerContext = createContext<LayerContextType | undefined>(undefined);

export const LayerProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
    const [state, dispatch] = useReducer(layerReducer, initialState);

    const createLayer = (type: Layer['type'], name: string, data: any) => {
        dispatch({ type: 'CREATE_LAYER', payload: { type, name, data } });
    };

    const updateLayer = (id: string, updates: Partial<Layer>) => {
        dispatch({ type: 'UPDATE_LAYER', payload: { id, updates } });
    };

    const deleteLayer = (id: string) => {
        dispatch({ type: 'DELETE_LAYER', payload: { id } });
    };

    const selectLayer = (id: string, multiSelect?: boolean) => {
        dispatch({ type: 'SELECT_LAYER', payload: { id, multiSelect } });
    };

    const reorderLayer = (id: string, newIndex: number) => {
        dispatch({ type: 'REORDER_LAYER', payload: { id, newIndex } });
    };

    const groupLayers = (layerIds: string[], groupName: string) => {
        dispatch({ type: 'GROUP_LAYERS', payload: { layerIds, groupName } });
    };

    const ungroupLayers = (groupId: string) => {
        dispatch({ type: 'UNGROUP_LAYERS', payload: { groupId } });
    };

    const clearSelection = () => {
        dispatch({ type: 'CLEAR_SELECTION' });
    };

    const loadLayers = (layers: Layer[]) => {
        dispatch({ type: 'LOAD_LAYERS', payload: { layers } });
    };

    return (
        <LayerContext.Provider
            value={{
                state,
                createLayer,
                updateLayer,
                deleteLayer,
                selectLayer,
                reorderLayer,
                groupLayers,
                ungroupLayers,
                clearSelection,
                loadLayers
            }}
        >
            {children}
        </LayerContext.Provider>
    );
};

export const useLayerContext = () => {
    const context = useContext(LayerContext);
    if (context === undefined) {
        throw new Error('useLayerContext must be used within a LayerProvider');
    }
    return context;
};
