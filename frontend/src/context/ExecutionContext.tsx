import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

type ExecutionState = {
  activeExecutionId?: string;
  fileName?: string;
  status?: string;
};

type ExecutionContextValue = ExecutionState & {
  setActiveExecution: (state: ExecutionState) => void;
  clearActiveExecution: () => void;
};

const ExecutionContext = createContext<ExecutionContextValue>({
  setActiveExecution: () => {},
  clearActiveExecution: () => {},
});

export function ExecutionProvider({ children }: { children: React.ReactNode }) {
  const [state, setState] = useState<ExecutionState>(() => {
    const stored = sessionStorage.getItem("activeExecution");
    return stored ? JSON.parse(stored) : {};
  });
  useEffect(() => {
    sessionStorage.setItem("activeExecution", JSON.stringify(state));
  }, [state]);
  const clearActiveExecution = useCallback(() => setState({}), []);
  const value = useMemo(
    () => ({
      ...state,
      setActiveExecution: setState,
      clearActiveExecution,
    }),
    [clearActiveExecution, state],
  );
  return <ExecutionContext.Provider value={value}>{children}</ExecutionContext.Provider>;
}

export function useExecutionContext() {
  return useContext(ExecutionContext);
}
