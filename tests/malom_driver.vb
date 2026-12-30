Public Sub Main()
        InitRules()
        For i As Integer = 0 To 23
            Dim mask As Integer = 0
            For j As Integer = 0 To 23
                If BoardGraph(i,j) Then mask = mask Or (1 << j)
            Next
            Console.WriteLine(mask)
        Next
        For i As Integer = 0 To 15
            Console.WriteLine((1 << MillPos(i,0)) Or (1 << MillPos(i,1)) Or (1 << MillPos(i,2)))
        Next
        While True
            Dim line As String = Console.ReadLine()
            If line Is Nothing Then Exit While
            Dim s As New GameState(Long.Parse(line))
            Dim codes As New List(Of Integer)
            If FutureKorongCount(s) >= 3 Then
                For Each m As Move In GetMoveList(s)
                    codes.Add(If(m.MoveType = MoveType.SetMove,31,m.hon) Or (m.hov << 5) Or (If(m.WithTaking,m.TakeHon,31) << 10))
                Next
            End If
            Console.WriteLine(String.Join(" ",codes))
        End While
    End Sub
End Module

Class GameState
    Public T(23), StoneCount(1), SetStoneCount(1), SideToMove As Integer
    Public KLE As Boolean
    Public Sub New(k As Long)
        SideToMove = CInt(k >> 56)
        For i As Integer = 0 To 23
            T(i) = -1
            For j As Integer = 0 To 1
                If (k And (1L << (24*j+i))) <> 0 Then
                    T(i) = j
                    StoneCount(j) += 1
                End If
            Next
        Next
        For j As Integer = 0 To 1
            SetStoneCount(j) = 9 - CInt((k >> (48+j*4)) And 15)
        Next
    End Sub
    Public Sub New(s As GameState)
        SideToMove = s.SideToMove
        T = DirectCast(s.T.Clone(), Integer())
        StoneCount = s.StoneCount
        SetStoneCount = s.SetStoneCount
    End Sub
End Class

Class Wrappers
    Class Constants
        Public Enum Variants
            std
            mora
        End Enum
        Public Shared [Variant] As Variants = Variants.std
    End Class
End Class
